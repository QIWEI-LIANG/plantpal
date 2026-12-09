import uuid
from datetime import timedelta
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from plants.models import UserPlant, PlantSpecies, PlantAccess, CareLog
from plants.care_service import record_care, undo_care

class RefinementTests(TestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory
        directory = TemporaryDirectory(prefix='plantpal-refinement-media-')
        self.addCleanup(directory.cleanup)
        temporary_media = override_settings(MEDIA_ROOT=directory.name)
        temporary_media.enable()
        self.addCleanup(temporary_media.disable)
        U=get_user_model()
        self.owner=U.objects.create_user(username='ref_owner', nickname='Owner')
        self.sitter=U.objects.create_user(username='ref_sitter', nickname='Sitter')
        self.other=U.objects.create_user(username='ref_other', nickname='Other')
        self.species=PlantSpecies.objects.create(slug='ref',name={'zh':'测试','en':'Test'})
        self.p=UserPlant.objects.create(owner=self.owner,species=self.species,nickname='Pot',location='Window')
        self.client=APIClient();self.client.force_authenticate(self.owner)
        self.url=f'/api/plants/{self.p.pk}/'
    def payload(self, **extra):
        return dict(observation='dry',outcome='watered',confirmed=True,request_id=str(uuid.uuid4()),**extra)
    def test_custom_plant_without_fabricated_catalog(self):
        n=PlantSpecies.objects.count()
        r=self.client.post('/api/plants/',{'nickname':'Mystery','location':'Desk','species':None,'custom_species':'Unknown fern','owner_notes':'Ask owner','check_interval_hours':48},format='json')
        self.assertEqual(r.status_code,201,r.data);self.assertIsNone(r.data['species'])
        self.assertEqual(PlantSpecies.objects.count(),n)
        p=UserPlant.objects.get(pk=r.data['id']);record_care(self.owner,p.pk,self.payload());p.refresh_from_db()
        self.assertAlmostEqual((p.next_check_at-timezone.now()).total_seconds()/3600,48,places=2)
    def test_correction_requires_confirmation_and_preserves_relations(self):
        grant=PlantAccess.objects.create(plant=self.p,caretaker=self.sitter)
        _,log=record_care(self.owner,self.p.pk,self.payload())
        r=self.client.patch(self.url,{'species':None,'custom_species':'Fern'},format='json');self.assertEqual(r.status_code,400)
        r=self.client.patch(self.url,{'species':None,'custom_species':'Fern','confirm_species_change':True},format='json');self.assertEqual(r.status_code,200)
        self.assertEqual(r.data['id'],str(self.p.pk));self.assertTrue(CareLog.objects.filter(pk=log.pk).exists());self.assertTrue(PlantAccess.objects.filter(pk=grant.pk).exists())
        r=self.client.patch(self.url,{'species':self.species.pk,'custom_species':'','confirm_species_change':True},format='json');self.assertEqual(r.status_code,200)
    def test_caretaker_cannot_correct_species(self):
        PlantAccess.objects.create(plant=self.p,caretaker=self.sitter);self.client.force_authenticate(self.sitter)
        self.assertEqual(self.client.patch(self.url,{'species':None,'confirm_species_change':True},format='json').status_code,404)
    def test_replay_stable_and_new_action_allowed(self):
        payload=self.payload();p,a=record_care(self.owner,self.p.pk,payload);due=p.next_check_at
        p,b=record_care(self.owner,self.p.pk,payload)
        self.assertEqual(a.pk,b.pk);self.assertEqual(p.next_check_at,due);self.assertEqual(p.care_logs.count(),1)
        record_care(self.owner,self.p.pk,self.payload());self.assertEqual(p.care_logs.count(),2)
    def test_replay_payload_conflict_rejected(self):
        payload=self.payload();record_care(self.owner,self.p.pk,payload)
        payload['outcome']='skipped'
        r=self.client.post(self.url+'care/',payload,format='json');self.assertEqual(r.status_code,409)
    def test_recurring_and_one_time_schedule(self):
        self.p.check_interval_hours=72;self.p.save()
        p,log=record_care(self.owner,self.p.pk,self.payload());self.assertEqual(p.next_check_at,log.timestamp+timedelta(hours=72))
        date=timezone.now()+timedelta(days=5)
        self.client.patch(self.url,{'next_check_at':date.isoformat()},format='json')
        p,_=record_care(self.owner,self.p.pk,self.payload());self.assertEqual(p.next_check_at,date)
        self.client.patch(self.url,{'next_check_at':(timezone.now()-timedelta(minutes=1)).isoformat()},format='json')
        p,log=record_care(self.owner,self.p.pk,self.payload());self.assertEqual(p.next_check_at,log.timestamp+timedelta(hours=72));self.assertFalse(p.schedule_override)
    def test_undo_restores_schedule_and_actor_trace(self):
        prior=self.p.next_check_at;PlantAccess.objects.create(plant=self.p,caretaker=self.sitter)
        p,log=record_care(self.sitter,self.p.pk,self.payload());p,log=undo_care(self.owner,p.pk,log.pk)
        self.assertEqual(p.next_check_at,prior);self.assertEqual(log.actor,self.sitter);self.assertEqual(log.undone_by,self.owner)
        self.assertIsNotNone(log.undone_at);self.assertEqual(p.care_logs.count(),1)
        self.assertEqual(self.client.get('/api/dashboard/').data['history'],0)
    def test_undo_does_not_overwrite_manual_schedule(self):
        _,log=record_care(self.owner,self.p.pk,self.payload());manual=timezone.now()+timedelta(days=8)
        self.client.patch(self.url,{'next_check_at':manual.isoformat()},format='json')
        p,_=undo_care(self.owner,self.p.pk,log.pk);self.assertEqual(p.next_check_at,manual)
    def test_undo_window_latest_and_actor_permissions(self):
        PlantAccess.objects.create(plant=self.p,caretaker=self.sitter)
        PlantAccess.objects.create(plant=self.p,caretaker=self.other)
        _,a=record_care(self.sitter,self.p.pk,self.payload());_,b=record_care(self.owner,self.p.pk,self.payload())
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(self.url+f'care/{b.pk}/undo/').status_code,403)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.post(self.url+f'care/{a.pk}/undo/').status_code,409)
        CareLog.objects.filter(pk=b.pk).update(timestamp=timezone.now()-timedelta(minutes=16))
        self.assertEqual(self.client.post(self.url+f'care/{b.pk}/undo/').status_code,409)
    def test_revocation_prevents_replay_and_undo(self):
        grant=PlantAccess.objects.create(plant=self.p,caretaker=self.sitter)
        payload=self.payload();_,log=record_care(self.sitter,self.p.pk,payload)
        grant.active=False;grant.save();self.client.force_authenticate(self.sitter)
        self.assertEqual(self.client.post(self.url+'care/',payload,format='json').status_code,404)
        self.assertEqual(self.client.post(self.url+f'care/{log.pk}/undo/').status_code,404)
    def test_invalid_recurring_interval(self):
        for value in [0,-2,8761]:
            self.assertEqual(self.client.patch(self.url,{'check_interval_hours':value},format='json').status_code,400)

    def test_custom_cover_survives_species_correction(self):
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        image = BytesIO()
        Image.new('RGB', (32, 32), 'green').save(image, format='PNG')
        response = self.client.post('/api/plants/', {
            'nickname': 'Custom cover', 'location': 'Desk', 'custom_species': 'Fern',
            'cover': SimpleUploadedFile('fern.png', image.getvalue(), content_type='image/png'),
        }, format='multipart')
        self.assertEqual(response.status_code, 201, response.data)
        url = '/api/plants/' + response.data['id'] + '/'
        cover = response.data['cover_url']
        original = b''.join(self.client.get(cover).streaming_content)
        response = self.client.patch(url, {'species': self.species.pk, 'confirm_species_change': True}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['cover_url'], cover)
        self.assertEqual(b''.join(self.client.get(cover).streaming_content), original)

    def test_replay_after_undo_does_not_reactivate_record(self):
        payload = self.payload()
        _, log = record_care(self.owner, self.p.pk, payload)
        restored, _ = undo_care(self.owner, self.p.pk, log.pk)
        due = restored.next_check_at
        plant, replay = record_care(self.owner, self.p.pk, payload)
        self.assertEqual(plant.next_check_at, due)
        self.assertIsNotNone(replay.undone_at)
        self.assertEqual(plant.care_logs.count(), 1)
