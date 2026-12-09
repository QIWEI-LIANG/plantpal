from datetime import timedelta
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from config.errors import BusinessError
from .models import CareLog, UserPlant
from .permissions import accessible_plants
from .serializers import CareInputSerializer

@transaction.atomic
def record_care(user, plant_id, data):
    plant = get_object_or_404(accessible_plants(user), pk=plant_id)
    serializer = CareInputSerializer(data=data)
    serializer.is_valid(raise_exception=True)
    values = serializer.validated_data
    key = values.get("request_id")
    if key:
        existing = CareLog.objects.filter(request_id=key).first()
        if existing:
            if (existing.plant_id != plant.id or existing.actor_id != user.id or
                    existing.observation != values["observation"] or existing.outcome != values["outcome"] or existing.notes != values["notes"]):
                raise BusinessError("重试内容与原记录不同，请重新检查。", "Retry differs from the original check. Start a new check.", status=409)
            return plant, existing
    now = timezone.now()
    outcome = values["outcome"]
    previous = plant.next_check_at
    override = plant.schedule_override
    # Explicit future one-time dates remain until reached or changed by the owner.
    if outcome == "later" or not (override and previous > now):
        plant.next_check_at = now + timedelta(hours=2 if outcome == "later" else (plant.check_interval_hours or 24))
        plant.schedule_override = False
    log = CareLog.objects.create(
        plant=plant, actor=user, role="owner" if plant.owner_id == user.id else "caretaker",
        observation=values["observation"], outcome=outcome, timestamp=now,
        notes=values["notes"], request_id=key, previous_check_at=previous, previous_override=override,
        scheduled_check_at=plant.next_check_at,
    )
    plant.save(update_fields=["next_check_at", "schedule_override"])
    return plant, log

@transaction.atomic
def undo_care(user, plant_id, log_id):
    plant = get_object_or_404(accessible_plants(user), pk=plant_id)
    log = get_object_or_404(CareLog, pk=log_id, plant=plant)
    if user.id not in (plant.owner_id, log.actor_id):
        raise BusinessError("只能撤销本人记录，主人可撤销此盆记录。", "Only the actor or plant owner can undo this record.", status=403)
    if log.undone_at:
        return plant, log
    if (log.previous_check_at is None or log.timestamp < timezone.now() - timedelta(minutes=15) or
            plant.care_logs.filter(id__gt=log.id, undone_at__isnull=True).exists()):
        raise BusinessError("只能在15分钟内撤销最新的有效记录。", "Only the latest active record can be undone within 15 minutes.", status=409)
    # Never overwrite a schedule edited separately after the care action.
    if plant.next_check_at == log.scheduled_check_at:
        plant.next_check_at = log.previous_check_at
        plant.schedule_override = log.previous_override
        plant.save(update_fields=["next_check_at", "schedule_override"])
    log.undone_at = timezone.now()
    log.undone_by = user
    log.save(update_fields=["undone_at", "undone_by"])
    return plant, log


@transaction.atomic
def hide_undone_care(user, plant_id, log_id):
    # Owner check is independent of caretaker read/care access.
    plant = get_object_or_404(UserPlant, pk=plant_id, owner=user)
    log = get_object_or_404(CareLog, pk=log_id, plant=plant)
    if not log.undone_at:
        raise BusinessError("请先撤销记录，不能直接删除有效养护。", "Undo the record first. Effective care cannot be deleted directly.", status=409)
    if not log.hidden_at:
        log.hidden_at = timezone.now()
        log.hidden_by = user
        log.save(update_fields=["hidden_at", "hidden_by"])
    # Keep the request UUID and audit row so an old request cannot replay as new care.
    return log
