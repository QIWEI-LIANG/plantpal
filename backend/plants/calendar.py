from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from django.conf import settings
from django.utils import timezone
from config.errors import BusinessError

def request_zone(request):
    name = request.headers.get('X-PlantPal-Timezone', settings.TIME_ZONE) if request else settings.TIME_ZONE
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise BusinessError('时区无效，请刷新后重试。', 'Invalid time zone. Refresh and retry.')

def day_bounds(request, date=None):
    zone = request_zone(request)
    date = date or timezone.now().astimezone(zone).date()
    try:
        return datetime.combine(date, time.min, zone), datetime.combine(date + timedelta(days=1), time.min, zone)
    except (OverflowError, ValueError):
        raise BusinessError('日期超出可查询范围。', 'The date is outside the supported query range.')

def check_status(plant, request):
    start, end = day_bounds(request)
    if plant.next_check_at < start:
        return 'overdue'
    return 'scheduled' if plant.next_check_at >= end else 'due'
