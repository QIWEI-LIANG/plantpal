from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone

class RefinementMigrationTests(TransactionTestCase):
    def test_existing_data_and_relations_survive(self):
        executor=MigrationExecutor(connection)
        old=('plants','0002_userplant_cover')
        target=('plants','0003_carelog_previous_check_at_carelog_previous_override_and_more')
        executor.migrate([old])
        apps=executor.loader.project_state([old]).apps
        U=apps.get_model('accounts','User');u=U.objects.create(username='migration_owner',nickname='Owner');v=U.objects.create(username='migration_sitter',nickname='Sitter')
        S=apps.get_model('plants','PlantSpecies');s=S.objects.create(slug='migration-species')
        P=apps.get_model('plants','UserPlant');when=timezone.now();p=P.objects.create(owner_id=u.pk,species_id=s.pk,nickname='Keep',location='Desk',owner_notes='Keep notes',cover='plant-covers/existing.jpg',next_check_at=when)
        L=apps.get_model('plants','CareLog');log=L.objects.create(plant_id=p.pk,actor_id=v.pk,role='caretaker',observation='dry',outcome='watered')
        A=apps.get_model('plants','PlantAccess');grant=A.objects.create(plant_id=p.pk,caretaker_id=v.pk)
        executor=MigrationExecutor(connection);executor.migrate([target]);apps=executor.loader.project_state([target]).apps
        current=apps.get_model('plants','UserPlant').objects.get(pk=p.pk)
        self.assertEqual(current.species_id,s.pk);self.assertEqual(current.cover.name,'plant-covers/existing.jpg');self.assertEqual(current.next_check_at,when);self.assertTrue(current.schedule_override)
        self.assertEqual(current.owner_notes,'Keep notes');self.assertEqual(current.nickname,'Keep')
        self.assertTrue(apps.get_model('plants','CareLog').objects.filter(pk=log.pk,actor_id=v.pk).exists())
        self.assertTrue(apps.get_model('plants','PlantAccess').objects.filter(pk=grant.pk,active=True).exists())
