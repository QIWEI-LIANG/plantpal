import uuid
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from plants.models import UserPlant, CareLog, PlantAccess
from plants.care_service import record_care, undo_care

class UndoneDeletionTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.owner = U.objects.create_user(username='hide_owner', nickname='Owner')
        self.sitter = U.objects.create_user(username='hide_sitter', nickname='Sitter')
        self.stranger = U.objects.create_user(username='hide_stranger', nickname='Stranger')
        self.plant = UserPlant.objects.create(owner=self.owner, nickname='Fern', location='Desk', check_interval_hours=48)
        PlantAccess.objects.create(plant=self.plant, caretaker=self.sitter)
        self.payload = dict(request_id=str(uuid.uuid4()), observation='dry', outcome='watered', confirmed=True)
        _, self.log = record_care(self.sitter, self.plant.pk, self.payload)
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.url = f'/api/plants/{self.plant.pk}/care/{self.log.pk}/'

    def undo(self):
        return undo_care(self.owner, self.plant.pk, self.log.pk)

    def test_effective_rejected_and_only_owner_may_hide(self):
        self.assertEqual(self.client.delete(self.url).status_code, 409)
        self.undo()
        for user in [self.sitter, self.stranger]:
            self.client.force_authenticate(user)
            self.assertEqual(self.client.delete(self.url).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.delete(self.url).status_code, 403)
        self.assertIsNone(CareLog.objects.get(pk=self.log.pk).hidden_at)

    def test_hidden_history_preserves_schedule_stats_audit_and_replay(self):
        self.undo()
        before = self.client.get(f'/api/plants/{self.plant.pk}/').data
        stats = self.client.get('/api/dashboard/').data
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        log = CareLog.objects.get(pk=self.log.pk)
        self.assertIsNotNone(log.hidden_at)
        self.assertEqual(log.hidden_by, self.owner)
        self.assertEqual(log.actor, self.sitter)
        for user in [self.owner, self.sitter]:
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get('/api/care-logs/').data['count'], 0)
        self.client.force_authenticate(self.owner)
        after = self.client.get(f'/api/plants/{self.plant.pk}/').data
        for field in ['next_check_at', 'check_interval_hours', 'schedule_override']:
            self.assertEqual(before[field], after[field])
        self.assertEqual(stats['history'], self.client.get('/api/dashboard/').data['history'])
        replay_plant, replay = record_care(self.sitter, self.plant.pk, self.payload)
        self.assertEqual(replay.pk, log.pk)
        self.assertIsNotNone(replay.hidden_at)
        self.assertEqual(self.plant.care_logs.count(), 1)
        self.assertEqual(self.client.get('/api/care-logs/').data['count'], 0)
        self.assertEqual(replay_plant.next_check_at.isoformat(), self.plant.next_check_at.isoformat())

    def test_serialized_undo_name_and_owner_delete_capability(self):
        self.undo()
        data = self.client.get('/api/care-logs/').data['results'][0]
        self.assertEqual(data['undone_by_user']['nickname'], 'Owner')
        self.assertTrue(data['can_delete'])
        self.client.force_authenticate(self.sitter)
        self.assertFalse(self.client.get('/api/care-logs/').data['results'][0]['can_delete'])

    def test_other_effective_records_unchanged(self):
        self.undo()
        key = dict(self.payload, request_id=str(uuid.uuid4()))
        _, active = record_care(self.owner, self.plant.pk, key)
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        history = self.client.get('/api/care-logs/').data
        self.assertEqual(history['count'], 1)
        self.assertEqual(history['results'][0]['id'], active.pk)
        self.assertEqual(self.client.get('/api/dashboard/').data['history'], 1)

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

class HiddenCareMigrationTests(TransactionTestCase):
    def test_existing_undone_and_effective_rows_survive_additive_migration(self):
        old = ('plants', '0003_carelog_previous_check_at_carelog_previous_override_and_more')
        new = ('plants', '0004_carelog_hidden_at_carelog_hidden_by')
        executor = MigrationExecutor(connection)
        executor.migrate([old])
        try:
            apps = executor.loader.project_state([old]).apps
            user = apps.get_model('accounts', 'User').objects.create(username='hidden_migration', nickname='Owner')
            plant = apps.get_model('plants', 'UserPlant').objects.create(owner_id=user.pk, nickname='Keep', location='Desk', check_interval_hours=48, schedule_override=True)
            model = apps.get_model('plants', 'CareLog')
            key = uuid.uuid4()
            log = model.objects.create(plant_id=plant.pk, actor_id=user.pk, role='owner', observation='dry', outcome='watered', request_id=key, undone_at=timezone.now(), undone_by_id=user.pk)
            active = model.objects.create(plant_id=plant.pk, actor_id=user.pk, role='owner', observation='damp', outcome='skipped')
            original = list(model.objects.values().order_by('pk'))
            executor = MigrationExecutor(connection)
            executor.migrate([new])
            apps = executor.loader.project_state([new]).apps
            rows = list(apps.get_model('plants', 'CareLog').objects.values().order_by('pk'))
            for before, after in zip(original, rows):
                self.assertTrue(all(after[field] == value for field, value in before.items()))
                self.assertIsNone(after['hidden_at'])
                self.assertIsNone(after['hidden_by_id'])
            self.assertEqual(len(rows), 2)
            self.assertEqual(apps.get_model('plants', 'UserPlant').objects.get(pk=plant.pk).check_interval_hours, 48)
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
