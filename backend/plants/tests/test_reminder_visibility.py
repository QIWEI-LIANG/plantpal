from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from plants.models import UserPlant, PlantAccess
from community.models import Friendship

class ReminderVisibilityTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.owner = U.objects.create_user(username='bell_owner',nickname='Owner')
        self.sitter = U.objects.create_user(username='bell_sitter',nickname='Sitter')
        self.other = U.objects.create_user(username='bell_other',nickname='Other')
        for u in [self.sitter,self.other]:
            low,high=sorted([self.owner.pk,u.pk])
            Friendship.objects.create(user_low_id=low,user_high_id=high,requester=self.owner,status='accepted')
        self.plants = [UserPlant.objects.create(owner=self.owner,nickname=f'Plant {i}',location='Desk') for i in range(5)]
        self.c=APIClient();self.c.force_authenticate(self.owner)
    def flags(self):
        return {r['id']:r['can_remind_friend'] for r in self.c.get('/api/plants/?scope=owned').data['results']}
    def test_no_grants_friendship_only_and_mixed_grants(self):
        self.assertFalse(any(self.flags().values()))
        PlantAccess.objects.create(plant=self.plants[0],caretaker=self.sitter)
        PlantAccess.objects.create(plant=self.plants[1],caretaker=self.sitter)
        PlantAccess.objects.create(plant=self.plants[1],caretaker=self.other)
        flags=self.flags();self.assertEqual(sum(flags.values()),2)
        self.assertTrue(flags[str(self.plants[0].pk)])
        self.assertTrue(flags[str(self.plants[1].pk)])
    def test_revoke_and_caretaker_direction(self):
        a=PlantAccess.objects.create(plant=self.plants[0],caretaker=self.sitter)
        self.c.force_authenticate(self.sitter)
        r=self.c.get('/api/plants/?scope=caretaking').data['results']
        self.assertEqual(len(r),1);self.assertTrue(r[0]['can_remind_friend'])
        a.active=False;a.save()
        self.assertEqual(self.c.get('/api/plants/?scope=caretaking').data['count'],0)
        self.c.force_authenticate(self.owner)
        self.assertFalse(self.flags()[str(self.plants[0].pk)])
    def test_flag_agrees_with_recipient_api_and_does_not_expose_grants(self):
        PlantAccess.objects.create(plant=self.plants[0],caretaker=self.sitter)
        for plant in self.plants:
            row=next(r for r in self.c.get('/api/plants/').data['results'] if r['id']==str(plant.pk))
            recipients=self.c.get(f'/api/plants/{plant.pk}/reminder-recipients/').data
            self.assertEqual(row['can_remind_friend'],bool(recipients))
            self.assertNotIn('accesses',row)
        Friendship.objects.update(status='rejected')
        # UX16.2: an existing active grant remains authoritative.
        self.assertEqual(sum(self.flags().values()),1)
    def test_list_query_count_does_not_grow_per_plant(self):
        # Same number of list/permission/identity SQL requests for one or many pots.
        from django.test.utils import CaptureQueriesContext
        from django.db import connection
        with CaptureQueriesContext(connection) as first:
            self.c.get('/api/plants/?search=Plant 0')
        with CaptureQueriesContext(connection) as many:
            self.c.get('/api/plants/')
        self.assertEqual(len(first),len(many))
