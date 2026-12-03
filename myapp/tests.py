import uuid
from datetime import date, datetime, timedelta, timezone as dt_timezone
from unittest import mock

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from myapp.models import (
    DailyChantingRecord, Guru, Mantra, SyncBatch, UserMantraProgress, Users,
)


def make_profile(email='a@example.com'):
    auth = User.objects.create_user(username=email, password='pw12345!x')
    return Users.objects.create(
        name='Test', email=email, phone='1', photo='', dob='2000-01-01', gender='M',
        birthstar='x', place='p', pin='1', post='p', district='d', state='s',
        country='India', AUTHUSER=auth)


class SyncBase(TestCase):
    def setUp(self):
        gauth = User.objects.create_user(username='guru@example.com', password='pw12345!x')
        self.guru = Guru.objects.create(
            name='G', email='guru@example.com', phone='1', photo='', dob='1980-01-01',
            gender='M', description='d', place='p', pin='1', post='p', district='d',
            state='s', AUTHUSER=gauth)
        self.mantra = Mantra.objects.create(
            GURU=self.guru, title='Om Namah Shivaya', mantra_text='ॐ नमः शिवाय',
            daily_limit=108, total_count_goal=1000, order=1)
        self.profile = make_profile()
        token = Token.objects.create(user=self.profile.AUTHUSER)
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        self.today = timezone.localdate()

    def sync(self, count, mantra=None, date=None, batch_id=None):
        return self.client.post('/myapp/api/sync-japa/', {
            'batch_id': batch_id or str(uuid.uuid4()),
            'entries': [{'mantra_id': (mantra or self.mantra).id,
                         'date': (date or self.today).isoformat(),
                         'count': count}],
        }, format='json')


class SyncTests(SyncBase):
    def test_requires_login(self):
        res = APIClient().post('/myapp/api/sync-japa/', {}, format='json')
        self.assertEqual(res.status_code, 401)

    def test_counts_are_saved(self):
        res = self.sync(40)
        self.assertEqual(res.status_code, 200)
        r = res.data['results'][0]
        self.assertEqual((r['accepted'], r['daily_count'], r['remaining_today']), (40, 40, 68))
        self.assertEqual(UserMantraProgress.objects.get().total_chanted, 40)

    def test_daily_limit_is_enforced_by_server(self):
        self.sync(100)
        r = self.sync(20).data['results'][0]
        self.assertEqual(r['accepted'], 8)          # only 8 left of 108
        self.assertEqual(r['reason'], 'daily_limit_reached')
        self.assertEqual(r['daily_count'], 108)
        again = self.sync(5).data['results'][0]
        self.assertEqual(again['accepted'], 0)
        self.assertEqual(DailyChantingRecord.objects.get().count, 108)

    def test_retry_with_same_batch_id_does_not_double_count(self):
        bid = str(uuid.uuid4())
        first = self.sync(30, batch_id=bid).data
        second = self.sync(30, batch_id=bid).data
        self.assertEqual(first, second)
        self.assertEqual(DailyChantingRecord.objects.get().count, 30)
        self.assertEqual(SyncBatch.objects.count(), 1)

    def test_total_goal_completes_mantra(self):
        self.mantra.total_count_goal = 50
        self.mantra.save()
        r = self.sync(60).data['results'][0]
        self.assertEqual(r['accepted'], 50)
        self.assertTrue(r['mantra_completed'])
        self.assertEqual(self.sync(1).data['results'][0]['reason'], 'mantra_completed')

    def test_old_and_future_dates_rejected(self):
        old = self.sync(5, date=self.today - timedelta(days=5)).data['results'][0]
        future = self.sync(5, date=self.today + timedelta(days=1)).data['results'][0]
        self.assertEqual(old['reason'], 'date_out_of_range')
        self.assertEqual(future['reason'], 'date_out_of_range')
        self.assertFalse(DailyChantingRecord.objects.exists())

    def test_offline_yesterday_counts_go_to_yesterday(self):
        y = self.today - timedelta(days=1)
        self.sync(50, date=y)
        self.sync(50)
        self.assertEqual(DailyChantingRecord.objects.get(date=y).count, 50)
        self.assertEqual(DailyChantingRecord.objects.get(date=self.today).count, 50)

    def test_unknown_and_inactive_mantra(self):
        self.mantra.is_active = False
        self.mantra.save()
        self.assertEqual(self.sync(5).data['results'][0]['reason'], 'unknown_mantra')

    def test_validation_errors(self):
        bad = [
            {'batch_id': 'not-a-uuid', 'entries': [{'mantra_id': 1, 'date': '2026-01-01', 'count': 1}]},
            {'batch_id': str(uuid.uuid4()), 'entries': []},
            {'batch_id': str(uuid.uuid4()), 'entries': [{'mantra_id': 1, 'date': '2026-01-01', 'count': -3}]},
            {'batch_id': str(uuid.uuid4()), 'entries': [{'mantra_id': 1, 'date': '2026-01-01', 'count': 10**9}]},
        ]
        for body in bad:
            self.assertEqual(self.client.post('/myapp/api/sync-japa/', body, format='json').status_code, 400, body)

    def test_users_are_isolated(self):
        self.sync(10)
        other = make_profile('b@example.com')
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Token {Token.objects.create(user=other.AUTHUSER).key}')
        res = c.post('/myapp/api/sync-japa/', {'batch_id': str(uuid.uuid4()), 'entries': [
            {'mantra_id': self.mantra.id, 'date': self.today.isoformat(), 'count': 7}]}, format='json')
        self.assertEqual(res.data['results'][0]['daily_count'], 7)

    def test_guru_account_cannot_sync(self):
        gtoken = Token.objects.create(user=self.guru.AUTHUSER)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f'Token {gtoken.key}')
        res = c.post('/myapp/api/sync-japa/', {'batch_id': str(uuid.uuid4()), 'entries': [
            {'mantra_id': self.mantra.id, 'date': self.today.isoformat(), 'count': 1}]}, format='json')
        self.assertEqual(res.status_code, 403)


class TodayTests(SyncBase):
    def test_returns_mantras_and_today_counts(self):
        self.sync(25)
        res = self.client.get('/myapp/api/japa-today/')
        self.assertEqual(res.status_code, 200)
        m = res.data['mantras'][0]
        self.assertEqual((m['title'], m['daily_count'], m['remaining_today']), ('Om Namah Shivaya', 25, 83))
        self.assertEqual(res.data['server_date'], self.today.isoformat())

    def test_single_query_budget(self):
        for i in range(5):
            Mantra.objects.create(GURU=self.guru, title=f'm{i}', mantra_text='x', order=i + 2)
        # token + profile + mantras + progress + daily = 5, however many mantras exist
        with self.assertNumQueries(5):
            self.client.get('/myapp/api/japa-today/')


class TimezoneTests(SyncBase):
    def test_day_rolls_over_at_indian_midnight_not_utc(self):
        # 2026-10-28 20:00 UTC is already 2026-10-29 01:30 in India.
        fake_now = datetime(2026, 10, 28, 20, 0, tzinfo=dt_timezone.utc)
        with mock.patch('django.utils.timezone.now', return_value=fake_now):
            r = self.sync(10, date=date(2026, 10, 29)).data['results'][0]
            self.assertEqual(r['accepted'], 10)            # IST "today"
            self.assertEqual(r['daily_count'], 10)
            self.assertEqual(self.client.get('/myapp/api/japa-today/').data['server_date'], '2026-10-29')
            # a UTC-based server would have called 2026-10-29 "future" and rejected it
