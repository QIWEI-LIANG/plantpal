from datetime import datetime, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo
from unittest.mock import patch
import uuid
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient
from plants.models import UserPlant, CareLog, PlantSpecies, PlantAccess
from plants.care_service import record_care, undo_care, hide_undone_care
from community.models import Notification, Friendship

class V3Tests(TestCase):
    def setUp(self):
        U=get_user_model()
        self.owner=U.objects.create_user(username='v3_owner',nickname='Owner')
        self.sitter=U.objects.create_user(username='v3_sitter',nickname='Sitter')
        self.other=U.objects.create_user(username='v3_other',nickname='Other')
        self.species=PlantSpecies.objects.create(slug='v3',name={'zh':'绿萝','en':'Pothos'},scientific='Epipremnum aureum')
        self.p=UserPlant.objects.create(owner=self.owner,species=self.species,nickname='Window Jade',location='Desk',check_interval_hours=48)
        PlantAccess.objects.create(plant=self.p,caretaker=self.sitter)
        low,high=sorted([self.owner.pk,self.sitter.pk])
        Friendship.objects.create(user_low_id=low,user_high_id=high,requester=self.owner,status='accepted')
        self.c=APIClient();self.c.force_authenticate(self.owner)
        self.url=f'/api/plants/{self.p.pk}/'
    def care(self,notes='',outcome='watered',key=None):
        return dict(observation='dry',outcome=outcome,confirmed=True,notes=notes,request_id=key or str(uuid.uuid4()))
    def test_full_history_search_date_pagination_and_hidden_privacy(self):
        for i in range(25):
            CareLog.objects.create(plant=self.p,actor=self.owner,role='owner',observation='dry',outcome='skipped',timestamp=datetime(2026,12,7,16,30,tzinfo=dt_timezone.utc))
        for query in ['Window','pOtHoS','绿萝','Epipremnum']:
            r=self.c.get('/api/care-logs/',{'search':query,'date':'2026-12-08'},HTTP_X_PLANTPAL_TIMEZONE='Asia/Shanghai')
            self.assertEqual(r.data['count'],25);self.assertEqual(len(r.data['results']),20);self.assertEqual(r.data['total_visible'],25)
        self.assertEqual(self.c.get('/api/care-logs/',{'date':'2026-12-07'},HTTP_X_PLANTPAL_TIMEZONE='America/New_York').data['count'],25)
        self.assertEqual(self.c.get('/api/care-logs/',{'search':'none'}).data['count'],0)
        self.c.force_authenticate(self.other);self.assertEqual(self.c.get('/api/care-logs/',{'search':'Pothos'}).data['count'],0)
        self.c.force_authenticate(self.owner)
        self.p.species=None;self.p.custom_species='Unknown fern';self.p.save()
        self.assertEqual(self.c.get('/api/care-logs/',{'search':'FERN'}).data['count'],25)
    def test_calendar_timezone_midnight_dst_and_invalid_zone(self):
        self.p.next_check_at=datetime(2026,12,8,20,0,tzinfo=dt_timezone.utc);self.p.save()
        with patch('django.utils.timezone.now',return_value=datetime(2026,12,8,16,tzinfo=dt_timezone.utc)):
            self.assertEqual(self.c.get(self.url,HTTP_X_PLANTPAL_TIMEZONE='America/New_York').data['check_status'],'due')
            self.assertEqual(self.c.get(self.url,HTTP_X_PLANTPAL_TIMEZONE='Asia/Shanghai').data['check_status'],'due')
            # Shanghai has moved to Dec9; an earlier Dec8 appointment is overdue there.
            self.p.next_check_at=datetime(2026,12,8,10,tzinfo=dt_timezone.utc);self.p.save()
            self.assertEqual(self.c.get(self.url,HTTP_X_PLANTPAL_TIMEZONE='Asia/Shanghai').data['check_status'],'overdue')
            self.assertEqual(self.c.get(self.url,HTTP_X_PLANTPAL_TIMEZONE='America/New_York').data['check_status'],'due')
        self.assertEqual(self.c.get(self.url,HTTP_X_PLANTPAL_TIMEZONE='bad/zone').status_code,400)
        from plants.calendar import day_bounds
        request=type('Request',(),{'headers':{'X-PlantPal-Timezone':'America/New_York'}})()
        start,end=day_bounds(request,datetime(2027,3,14).date())
        self.assertEqual((end.astimezone(dt_timezone.utc)-start.astimezone(dt_timezone.utc)).total_seconds(),23*3600)
    def test_daily_notifications_dedupe_read_reschedule_and_revocation(self):
        for i in range(3):self.c.get('/api/dashboard/');self.c.get('/api/notifications/')
        self.assertEqual(Notification.objects.filter(kind='daily_care',recipient=self.owner).count(),1)
        note=Notification.objects.get(kind='daily_care',recipient=self.owner)
        self.c.patch(f'/api/notifications/{note.pk}/',{'is_read':True},format='json')
        self.c.get('/api/dashboard/');note.refresh_from_db();self.assertTrue(note.is_read)
        self.c.force_authenticate(self.sitter);self.c.get('/api/dashboard/')
        self.assertEqual(Notification.objects.filter(kind='daily_care',recipient=self.sitter).count(),1)
        PlantAccess.objects.filter(plant=self.p).update(active=False)
        data=self.c.get('/api/notifications/').data['results']
        n=next(n for n in data if n['kind']=='daily_care');self.assertIsNone(n['plant']);self.assertIsNone(n['plant_name']);self.assertFalse(n['can_open']);self.assertTrue(n['is_read'])
    def test_completion_and_snooze_update_daily_notification_without_schedule_corruption(self):
        self.c.get('/api/dashboard/')
        self.c.post(self.url+'care/',self.care('Later','later'),format='json')
        date=UserPlant.objects.get(pk=self.p.pk).next_check_at
        self.assertAlmostEqual((date-timezone.now()).total_seconds(),7200,delta=5)
        self.c.get('/api/dashboard/')
        self.assertEqual(Notification.objects.filter(kind='daily_care',recipient=self.owner,is_read=False).count(),0)
        self.assertEqual(UserPlant.objects.get(pk=self.p.pk).check_interval_hours,48)
    def test_friend_recipients_replay_cooldown_and_no_side_effects(self):
        self.assertEqual(self.c.get(self.url+'reminder-recipients/').data[0]['id'],self.sitter.pk)
        body={'plant':str(self.p.pk),'recipient':self.sitter.pk,'request_id':str(uuid.uuid4())}
        before=self.p.next_check_at
        self.assertEqual(self.c.post('/api/notifications/',body,format='json').status_code,201)
        self.assertEqual(self.c.post('/api/notifications/',body,format='json').status_code,201)
        self.assertEqual(Notification.objects.filter(kind='plant_reminder').count(),1)
        body['request_id']=str(uuid.uuid4());self.assertEqual(self.c.post('/api/notifications/',body,format='json').status_code,429)
        self.c.force_authenticate(self.sitter)
        body.update(recipient=self.owner.pk,request_id=str(uuid.uuid4()))
        self.assertEqual(self.c.post('/api/notifications/',body,format='json').status_code,201)
        self.p.refresh_from_db();self.assertEqual(self.p.next_check_at,before);self.assertEqual(CareLog.objects.count(),0)
        PlantAccess.objects.filter(plant=self.p).update(active=False)
        self.assertEqual(self.c.post('/api/notifications/',body,format='json').status_code,404)
    def test_care_notes_plain_text_replay_undo_and_hide(self):
        notes='黄叶 / new leaf <script>alert(1)</script>'
        body=self.care(notes)
        a=self.c.post(self.url+'care/',body,format='json');self.assertEqual(a.status_code,201)
        self.assertEqual(a.data['log']['notes'],notes)
        b=self.c.post(self.url+'care/',body,format='json');self.assertEqual(a.data['log']['id'],b.data['log']['id'])
        body['notes']='different';self.assertEqual(self.c.post(self.url+'care/',body,format='json').status_code,409)
        body=self.care('x'*501);self.assertEqual(self.c.post(self.url+'care/',body,format='json').status_code,400)
        self.assertEqual(self.c.post(self.url+'care/',self.care('x'*500),format='json').status_code,201)
        newest=CareLog.objects.first();undo_care(self.owner,self.p.pk,newest.pk)
        self.assertEqual(CareLog.objects.get(pk=newest.pk).notes,'x'*500)
        hide_undone_care(self.owner,self.p.pk,newest.pk)
        self.assertEqual(self.c.get('/api/care-logs/',{'search':'Jade'}).data['count'],1)
    def test_caretaker_notes_and_cooldown_expiry(self):
        self.c.force_authenticate(self.sitter)
        r=self.c.post(self.url+'care/',self.care('代管：叶尖干枯'),format='json')
        self.assertEqual(r.status_code,201);self.assertEqual(r.data['log']['role'],'caretaker')
        self.c.force_authenticate(self.owner)
        self.assertEqual(self.c.get('/api/care-logs/').data['results'][0]['notes'],'代管：叶尖干枯')
        body={'recipient':self.sitter.pk,'plant':str(self.p.pk),'request_id':str(uuid.uuid4())}
        self.assertEqual(self.c.post('/api/notifications/',body,format='json').status_code,201)
        with patch('django.utils.timezone.now',return_value=timezone.now()+timedelta(minutes=6)):
            body['request_id']=str(uuid.uuid4())
            self.assertEqual(self.c.post('/api/notifications/',body,format='json').status_code,201)
        self.c.force_authenticate(self.other)
        self.assertEqual(self.c.get('/api/care-logs/').data['count'],0)
    def test_notification_day_changes_with_timezone_without_duplicate(self):
        instant=datetime(2026,12,8,23,tzinfo=dt_timezone.utc)
        self.p.next_check_at=datetime(2026,12,9,5,tzinfo=dt_timezone.utc);self.p.save()
        with patch('django.utils.timezone.now',return_value=instant):
            self.c.get('/api/dashboard/',HTTP_X_PLANTPAL_TIMEZONE='Asia/Shanghai')
            self.assertEqual(Notification.objects.filter(kind='daily_care').count(),1)
            data=self.c.get('/api/notifications/',HTTP_X_PLANTPAL_TIMEZONE='America/New_York').data['results'][0]
            self.assertEqual(data['task_state'],'upcoming');self.assertTrue(data['is_read'])
            self.c.get('/api/dashboard/',HTTP_X_PLANTPAL_TIMEZONE='Asia/Shanghai')
            self.assertEqual(Notification.objects.filter(kind='daily_care').count(),1)
    def test_friend_reminder_after_early_care_is_new_unread_request(self):
        self.p.next_check_at=timezone.now()+timedelta(hours=1);self.p.schedule_override=True;self.p.save()
        record_care(self.owner,self.p.pk,self.care('Early look'))
        body={'recipient':self.sitter.pk,'plant':str(self.p.pk),'request_id':str(uuid.uuid4())}
        self.assertEqual(self.c.post('/api/notifications/',body,format='json').status_code,201)
        self.c.force_authenticate(self.sitter)
        note=next(n for n in self.c.get('/api/notifications/').data['results'] if n['kind']=='plant_reminder')
        self.assertEqual(note['task_state'],'active');self.assertFalse(note['is_read'])

    def test_bad_history_dates_are_recoverable_validation_errors(self):
        for date in ['not-a-date','9999-12-31']:
            self.assertEqual(self.c.get('/api/care-logs/',{'date':date}).status_code,400)
