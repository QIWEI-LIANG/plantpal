import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from community.models import Notification
from plants.models import CareLog, PlantAccess, UserPlant


class SharedCareIdentityTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.owner = users.objects.create_user(username='identity_owner', nickname='Account A')
        self.sitter = users.objects.create_user(username='identity_sitter', nickname='Account B')
        self.other = users.objects.create_user(username='identity_other', nickname='')
        self.stranger = users.objects.create_user(username='identity_stranger')
        self.plants = [UserPlant.objects.create(owner=self.owner, nickname=name, location='Desk')
                       for name in ['Peace Lily', 'Aloe Vera', 'Monstera']]
        self.grants = [PlantAccess.objects.create(plant=plant, caretaker=self.sitter)
                       for plant in self.plants[:2]]
        self.c = APIClient()
        self.c.force_authenticate(self.owner)

    def rows(self, scope='owned'):
        return self.c.get('/api/plants/', {'scope': scope}).data['results']

    def test_owned_identity_and_multiple_caretakers_public_fields_only(self):
        PlantAccess.objects.create(plant=self.plants[0], caretaker=self.other)
        rows = {row['nickname']: row for row in self.rows()}
        self.assertEqual(len(rows['Peace Lily']['caretakers']), 2)
        self.assertEqual(rows['Aloe Vera']['caretakers'][0]['nickname'], 'Account B')
        self.assertEqual(rows['Monstera']['caretakers'], [])
        self.assertFalse(rows['Monstera']['can_remind_friend'])
        for person in rows['Peace Lily']['caretakers']:
            self.assertEqual(set(person), {'id', 'username', 'nickname'})
        detail = self.c.get(f'/api/plants/{self.plants[0].pk}/').data
        self.assertEqual(detail['caretakers'], rows['Peace Lily']['caretakers'])

    def test_caretaker_identity_permissions_and_no_other_caretaker_disclosure(self):
        PlantAccess.objects.create(plant=self.plants[0], caretaker=self.other)
        self.c.force_authenticate(self.sitter)
        rows = self.rows('caretaking')
        self.assertEqual({row['nickname'] for row in rows}, {'Peace Lily', 'Aloe Vera'})
        for row in rows:
            self.assertEqual(row['owner']['id'], self.owner.pk)
            self.assertTrue(row['can_remind_friend'])
            self.assertFalse(row['can_edit'])
            self.assertEqual(row['caretakers'], [])
        url = f'/api/plants/{self.plants[0].pk}/'
        self.assertEqual(self.c.patch(url, {'nickname': 'Forbidden'}, format='json').status_code, 404)
        self.assertEqual(self.c.delete(url).status_code, 404)
        self.assertEqual(self.c.get(url+'access/').status_code, 404)

    def test_active_grant_is_sufficient_without_friendship_and_bidirectional_no_side_effects(self):
        plant = self.plants[0]
        before = plant.next_check_at
        for sender, recipient in [(self.owner, self.sitter), (self.sitter, self.owner)]:
            self.c.force_authenticate(sender)
            self.assertEqual(self.c.get(f'/api/plants/{plant.pk}/reminder-recipients/').data[0]['id'], recipient.pk)
            body = {'plant': str(plant.pk), 'recipient': recipient.pk, 'request_id': str(uuid.uuid4())}
            self.assertEqual(self.c.post('/api/notifications/', body, format='json').status_code, 201)
            self.assertEqual(self.c.post('/api/notifications/', body, format='json').status_code, 201)
            body['request_id'] = str(uuid.uuid4())
            self.assertEqual(self.c.post('/api/notifications/', body, format='json').status_code, 429)
        self.assertEqual(Notification.objects.filter(kind='plant_reminder').count(), 2)
        plant.refresh_from_db()
        self.assertEqual(plant.next_check_at, before)
        self.assertEqual(CareLog.objects.count(), 0)

    def test_revocation_removes_identity_and_rejects_stale_and_unrelated_delivery(self):
        plant = self.plants[0]
        self.grants[0].active = False
        self.grants[0].save()
        row = next(row for row in self.rows() if row['id'] == str(plant.pk))
        self.assertEqual(row['caretakers'], [])
        self.assertFalse(row['can_remind_friend'])
        body = {'plant': str(plant.pk), 'recipient': self.sitter.pk, 'request_id': str(uuid.uuid4())}
        self.assertEqual(self.c.post('/api/notifications/', body, format='json').status_code, 404)
        self.c.force_authenticate(self.sitter)
        self.assertEqual(len(self.rows('caretaking')), 1)
        body['recipient'] = self.owner.pk
        self.assertEqual(self.c.post('/api/notifications/', body, format='json').status_code, 404)
        self.c.force_authenticate(self.stranger)
        self.assertEqual(self.rows('all'), [])
        self.assertEqual(self.c.get(f'/api/plants/{plant.pk}/reminder-recipients/').status_code, 404)
