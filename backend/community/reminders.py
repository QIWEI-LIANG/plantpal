from hashlib import sha256
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from django.shortcuts import get_object_or_404
from config.errors import BusinessError
from plants.calendar import day_bounds
from plants.permissions import accessible_plants
from plants.models import CareLog
from .models import Notification

def digest(value):
    return sha256(value.encode()).hexdigest()

def notification_state(note, request):
    if not note.plant_id or not request:
        return ('unavailable' if note.kind in ['daily_care', 'plant_reminder'] else 'message'), None
    plant = accessible_plants(request.user).filter(pk=note.plant_id).first()
    if not plant:
        return 'unavailable', None
    checked = CareLog.objects.filter(plant=plant, previous_check_at=note.scheduled_at, undone_at__isnull=True)
    if note.kind != 'daily_care':
        checked = checked.filter(timestamp__gte=note.created_at)
    if note.scheduled_at and checked.exists():
        return 'checked', plant
    if note.scheduled_at and note.scheduled_at != plant.next_check_at:
        return 'rescheduled', plant
    if note.kind == 'daily_care' and plant.next_check_at >= day_bounds(request)[1]:
        return 'upcoming', plant
    return 'active', plant

@transaction.atomic
def refresh_daily(request):
    now = timezone.now()
    _, end = day_bounds(request)
    for plant in accessible_plants(request.user).filter(next_check_at__lt=end):
        # A deliberate two-hour postponement does not immediately ring again.
        if plant.next_check_at > now and CareLog.objects.filter(plant=plant, outcome='later', scheduled_check_at=plant.next_check_at, undone_at__isnull=True).exists():
            continue
        key = digest(f'daily:{request.user.pk}:{plant.pk}:{plant.next_check_at.isoformat()}')
        Notification.objects.get_or_create(dedupe_key=key, defaults=dict(recipient=request.user, plant=plant, kind='daily_care', scheduled_at=plant.next_check_at, message='Check whether this plant needs watering today.'))
    # Historical tasks no longer inflate the unread task badge. Friendship messages remain intact.
    for note in Notification.objects.filter(recipient=request.user, is_read=False, kind__in=['daily_care', 'plant_reminder']):
        state, _ = notification_state(note, request)
        if state != 'active':
            note.is_read = True
            note.save(update_fields=['is_read'])

def eligible(plant, sender):
    if plant.owner_id != sender.id:
        return [plant.owner] if plant.accesses.filter(active=True, caretaker=sender).exists() else []
    return [access.caretaker for access in plant.accesses.filter(active=True).select_related('caretaker').order_by('id')]

@transaction.atomic
def send_plant_reminder(request, values):
    plant = get_object_or_404(accessible_plants(request.user), pk=values['plant'])
    recipient = values['recipient']
    get_object_or_404(accessible_plants(recipient), pk=plant.pk)
    if recipient.id not in [u.id for u in eligible(plant, request.user)]:
        raise BusinessError('对方没有有效的植物代管关系。', 'The recipient needs an active shared-care relationship.', status=403)
    key = digest(f'friend:{request.user.pk}:{values["request_id"]}') if values.get('request_id') else None
    if key:
        existing = Notification.objects.filter(dedupe_key=key).first()
        if existing:
            if existing.recipient_id != recipient.pk or existing.plant_id != plant.pk:
                raise BusinessError('重试内容与原提醒不同。', 'The retry differs from the original reminder.', status=409)
            return existing
    if Notification.objects.filter(sender=request.user, recipient=recipient, plant=plant, kind='plant_reminder', created_at__gt=timezone.now()-timedelta(minutes=5)).exists():
        raise BusinessError('这盆植物的提醒已发送，请5分钟后再试。', 'A reminder for this plant was sent recently. Try again after 5 minutes.', status=429)
    return Notification.objects.create(sender=request.user, recipient=recipient, plant=plant, kind='plant_reminder', scheduled_at=plant.next_check_at, dedupe_key=key, message='Please check this plant.')
