"""Server quota configuration with isolated data and mocked paid providers."""
import os
import unittest
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.config import DEFAULT_PUBLIC_QUOTAS, PUBLIC_QUOTA_SETTINGS, public_quota_settings
from backend.main import app
from backend.public_limits import POLICIES
from backend.db import connect, execute
from backend import spending
from tests import test_shopping as fixtures

REHEARSAL = {
    'FRONTDESK_CHAT_PER_MINUTE': '30',
    'FRONTDESK_CHAT_PER_HOUR': '120',
    'FRONTDESK_CHAT_PER_DAY': '240',
    'FRONTDESK_INQUIRIES_PER_MINUTE': '20',
    'FRONTDESK_INQUIRIES_PER_HOUR': '100',
}


class QuotaValidation(unittest.TestCase):
    def test_unset_defaults_and_documented_rehearsal(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(public_quota_settings(), DEFAULT_PUBLIC_QUOTAS)
        with patch.dict(os.environ, REHEARSAL, clear=True):
            self.assertEqual(public_quota_settings(), {
                'ai': ((60,30),(3600,120),(86400,240)), 'inquiry': ((60,20),(3600,100))})

    def test_each_setting_rejects_invalid_unbounded_or_disabled_values(self):
        for name, maximum in PUBLIC_QUOTA_SETTINGS.values():
            for value in ('', '0', '-1', '1.5', 'NaN', 'inf', 'unlimited', 'true', ' 5 ', '١', str(maximum+1), '9'*10000):
                with self.subTest(setting=name,value=value[:20]), patch.dict(os.environ, {name:value}, clear=True):
                    with self.assertRaises(RuntimeError) as error:
                        public_quota_settings()
                    self.assertLess(len(str(error.exception)),150)
                    self.assertIn(name,str(error.exception))

    def test_inclusive_bounds_are_valid(self):
        for values in ({name:'1' for name,_ in PUBLIC_QUOTA_SETTINGS.values()},
                       {name:str(maximum) for name,maximum in PUBLIC_QUOTA_SETTINGS.values()}):
            with patch.dict(os.environ,values,clear=True):
                configured=public_quota_settings()
                for operation, windows in configured.items():
                    for seconds, maximum in windows:
                        name,_=PUBLIC_QUOTA_SETTINGS[operation,seconds]
                        self.assertEqual(maximum,int(values[name]))

    def test_longer_windows_cannot_have_smaller_quotas(self):
        for values in ({'FRONTDESK_CHAT_PER_MINUTE':'9'}, {'FRONTDESK_CHAT_PER_HOUR':'25'},
                       {'FRONTDESK_INQUIRIES_PER_MINUTE':'21'}):
            with patch.dict(os.environ,values,clear=True), self.assertRaises(RuntimeError):
                public_quota_settings()

    def test_invalid_startup_fails_before_database_or_provider(self):
        with patch.dict(os.environ, {'FRONTDESK_CHAT_PER_MINUTE':'0'},clear=True), \
             patch('backend.public_limits.connect') as database, \
             patch('backend.showcase_ai.provider_call') as provider:
            with self.assertRaisesRegex(RuntimeError,'FRONTDESK_CHAT_PER_MINUTE'):
                with TestClient(app): pass
            database.assert_not_called()
            provider.assert_not_called()


class QuotaBehavior(unittest.TestCase):
    result = fixtures.Shopping.result
    envelope = fixtures.Shopping.envelope

    def setUp(self):
        fixtures.Shopping.setUp(self)
        self.production = patch.dict(POLICIES, DEFAULT_PUBLIC_QUOTAS, clear=True)
        self.production.start()
        self.settings = patch.dict(os.environ)
        self.settings.start()
        for name, _ in PUBLIC_QUOTA_SETTINGS.values(): os.environ.pop(name,None)

    def tearDown(self):
        self.settings.stop()
        self.production.stop()
        fixtures.Shopping.tearDown(self)

    def chat(self, client=None, **kwargs):
        return (client or self.client).post('/api/shop/a/assist', json={'message':'Help me choose'}, **kwargs)

    def test_configured_limits_are_shared_and_have_no_public_override(self):
        os.environ.update(FRONTDESK_CHAT_PER_MINUTE='2',FRONTDESK_CHAT_PER_HOUR='4',FRONTDESK_CHAT_PER_DAY='6')
        with patch('backend.public_limits.time.time',return_value=7201), \
             patch('backend.showcase_ai.provider_call',return_value=self.envelope(self.result())) as provider:
            for _ in range(2): self.assertEqual(self.chat().status_code,200)
            second_worker=TestClient(app)
            denied=second_worker.post('/api/shop/a/assist?rehearsal=true&limit=1000',
                json={'message':'Help me choose'},headers={'X-Forwarded-For':'203.0.113.9','X-Quota-Limit':'1000'})
            self.assertEqual(denied.status_code,429)
            self.assertEqual(denied.headers['retry-after'],'59')
            self.assertEqual(provider.call_count,2)
        public_config=self.client.get('/api/config').json()
        self.assertFalse(any('quota' in key.lower() or 'frontdesk_chat' in key.lower() for key in public_config))

    def test_configured_inquiry_limit_is_independent_of_chat(self):
        os.environ.update(FRONTDESK_INQUIRIES_PER_MINUTE='1',FRONTDESK_INQUIRIES_PER_HOUR='2')
        with patch('backend.public_limits.time.time',return_value=7201):
            for expected in (201,429):
                result=self.client.post('/api/shop/a/inquiries',json={'request_key':str(uuid.uuid4()),
                    'message':'Please help','contact':'synthetic@example.invalid','consent':True})
                self.assertEqual(result.status_code,expected)
            with patch('backend.showcase_ai.provider_call',return_value=self.envelope(self.result())):
                self.assertEqual(self.chat().status_code,200)

    def test_invalid_runtime_configuration_fails_closed_without_lifespan(self):
        os.environ['FRONTDESK_CHAT_PER_MINUTE']='0'
        with patch('backend.public_limits.connect') as database, patch('backend.showcase_ai.provider_call') as provider:
            self.assertEqual(self.chat().status_code,503)
            database.assert_not_called()
            provider.assert_not_called()

    def test_rehearsal_allows_more_turns_but_keeps_counters_across_restart(self):
        with patch('backend.public_limits.time.time',return_value=7201), \
             patch('backend.showcase_ai.provider_call',return_value=self.envelope(self.result())) as provider:
            for _ in range(4): self.assertEqual(self.chat().status_code,200)
            self.assertEqual(self.chat().status_code,429)
            os.environ.update(REHEARSAL)
            with TestClient(app) as restarted:
                for _ in range(5): self.assertEqual(self.chat(restarted).status_code,200)
            self.assertEqual(provider.call_count,9)
            with connect() as c:
                bucket=execute(c,"SELECT requests FROM public_request_limits WHERE operation='ai' AND window_seconds=60").fetchone()
                self.assertEqual(bucket['requests'],9)
            os.environ.update(FRONTDESK_CHAT_PER_MINUTE='4',FRONTDESK_CHAT_PER_HOUR='8',FRONTDESK_CHAT_PER_DAY='24')
            self.assertEqual(self.chat().status_code,429)
            self.assertEqual(provider.call_count,9)

    def test_quota_change_does_not_reset_or_bypass_spending_safeguards(self):
        os.environ.update(REHEARSAL)
        os.environ.update(AI_PREPARATION_BUDGET_USD='1.00', AI_AUTHORIZED_REMAINING_USD='4.97',
                          AI_PRESENTATION_RESERVE_USD='3.50', XAI_MODEL=spending.PRICED_MODEL)
        with patch('backend.showcase_ai.provider_call',return_value=self.envelope(self.result())):
            self.assertEqual(self.chat().status_code,200)
        def snapshot():
            with connect() as c:
                return (dict(execute(c,'SELECT * FROM ai_spend_budget').fetchone()),
                        execute(c,'SELECT calls FROM ai_budget').fetchone()['calls'],
                        [dict(r) for r in execute(c,'SELECT * FROM ai_spend_reservations').fetchall()])
        before=snapshot()
        os.environ.update(FRONTDESK_CHAT_PER_MINUTE='60',FRONTDESK_CHAT_PER_HOUR='240',FRONTDESK_CHAT_PER_DAY='480')
        with TestClient(app): pass
        self.assertEqual(snapshot(),before)
        with connect() as c:
            execute(c,'UPDATE ai_spend_budget SET preparation_reserved_micro_usd=preparation_micro_usd WHERE id=1')
        exhausted=snapshot()
        with patch('backend.showcase_ai.provider_call') as provider:
            self.assertEqual(self.chat().status_code,429)
            provider.assert_not_called()
        self.assertEqual(snapshot(),exhausted)
        self.assertEqual(os.environ['AI_CALL_LIMIT'],'30')  # Original isolated fixture cap, unchanged.
        self.assertEqual(os.environ['AI_PREPARATION_BUDGET_USD'],'1.00')
        self.assertEqual(os.environ['AI_PRESENTATION_RESERVE_USD'],'3.50')
