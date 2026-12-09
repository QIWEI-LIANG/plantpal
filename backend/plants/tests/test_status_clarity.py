from datetime import timedelta, datetime
from zoneinfo import ZoneInfo
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from plants.models import UserPlant
from plants.care_service import record_care

class StatusClarityTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='status_owner', nickname='Owner')
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_status_boundaries_are_exclusive_and_transition_without_schedule_writes(self):
        zone = ZoneInfo('Asia/Shanghai')
        now = datetime(2026, 12, 8, 12, tzinfo=zone)
        dates = [datetime(2026,12,9,tzinfo=zone), datetime(2026,12,8,23,59,tzinfo=zone), datetime(2026,12,8,tzinfo=zone), datetime(2026,12,7,23,59,tzinfo=zone)]
        plants = [UserPlant.objects.create(owner=self.user, nickname=str(n), location='Desk', next_check_at=date) for n,date in enumerate(dates)]
        with patch('django.utils.timezone.now', return_value=now):
            rows = self.client.get('/api/plants/').data['results']
            states = {str(p['id']): p['check_status'] for p in rows}
            self.assertEqual([states[str(p.pk)] for p in plants], ['scheduled','due','due','overdue'])
            summary = self.client.get('/api/dashboard/').data
            self.assertEqual((summary['scheduled'],summary['due'],summary['overdue']), (1,2,1))
        original = plants[0].next_check_at
        for hours, expected in [(12,'due'),(36,'overdue')]:
            with patch('django.utils.timezone.now', return_value=now+timedelta(hours=hours)):
                self.assertEqual(self.client.get(f'/api/plants/{plants[0].pk}/').data['check_status'], expected)
            plants[0].refresh_from_db()
            self.assertEqual(plants[0].next_check_at, original)

    def test_early_check_keeps_future_override_and_recurring_preference(self):
        now = timezone.now()
        plant = UserPlant.objects.create(owner=self.user, nickname='Early', location='Desk', next_check_at=now+timedelta(days=2), check_interval_hours=72, schedule_override=True)
        original = plant.next_check_at
        with patch('django.utils.timezone.now', return_value=now):
            plant, log = record_care(self.user, plant.pk, {'observation':'damp', 'outcome':'skipped', 'confirmed':True})
        self.assertEqual(plant.next_check_at, original)
        self.assertEqual(plant.check_interval_hours, 72)
        self.assertTrue(plant.schedule_override)
        self.assertEqual(log.outcome, 'skipped')
