from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from plants.models import PlantAccess, UserPlant

class ScheduleOnlyPatchTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username='schedule_owner', nickname='Owner')
        self.sitter = User.objects.create_user(username='schedule_sitter', nickname='Sitter')
        self.plant = UserPlant.objects.create(owner=self.owner, nickname='Keep', location='Desk', owner_notes='Keep notes', custom_species='Fern', check_interval_hours=72)
        PlantAccess.objects.create(plant=self.plant, caretaker=self.sitter)
        self.url = f'/api/plants/{self.plant.pk}/'
        self.client = APIClient()
        self.client.force_authenticate(self.owner)

    def test_schedule_only_patch_preserves_data_and_updates_status(self):
        for days, status in [(-1, 'overdue'), (0, 'due'), (1, 'scheduled')]:
            date = timezone.localtime().replace(hour=12, minute=0, second=0, microsecond=0) + timedelta(days=days)
            response = self.client.patch(self.url, {'next_check_at': date.isoformat()}, format='json')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data['check_status'], status)
            self.plant.refresh_from_db()
            self.assertEqual(self.plant.next_check_at, date)
            self.assertTrue(self.plant.schedule_override)
            self.assertEqual((self.plant.nickname, self.plant.location, self.plant.owner_notes, self.plant.check_interval_hours), ('Keep', 'Desk', 'Keep notes', 72))
        self.client.patch(self.url, {'nickname': 'Edited draft'}, format='json')
        self.plant.refresh_from_db()
        self.assertEqual(self.plant.next_check_at, date)

    def test_invalid_date_preserves_confirmed_schedule_and_caretaker_cannot_write(self):
        previous = self.plant.next_check_at
        self.assertEqual(self.client.patch(self.url, {'next_check_at': 'invalid'}, format='json').status_code, 400)
        self.plant.refresh_from_db()
        self.assertEqual(self.plant.next_check_at, previous)
        self.client.force_authenticate(self.sitter)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(self.client.patch(self.url, {'next_check_at': timezone.now().isoformat()}, format='json').status_code, 404)
