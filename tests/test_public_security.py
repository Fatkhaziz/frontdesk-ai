"""Abuse and publication regressions against isolated SQLite; never real services."""
import json
import uuid
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient

from tests import test_shopping as fixtures
from backend.main import app
from backend.db import connect, execute
from backend.public_limits import POLICIES


class PublicSecurity(unittest.TestCase):
    setUp = fixtures.Shopping.setUp
    tearDown = fixtures.Shopping.tearDown
    result = fixtures.Shopping.result
    envelope = fixtures.Shopping.envelope

    def test_all_question_routes_share_visitor_quota_across_tenants_and_workers(self):
        with patch.dict(POLICIES, {'ai': ((60, 4), (3600, 8))}), patch('backend.public_limits.time.time', return_value=7201), patch('backend.showcase_ai.provider_call', return_value=self.envelope(self.result())) as provider:
            for _ in range(4):
                self.assertEqual(self.client.post('/api/shop/a/assist', json={'message': 'Help me choose'}).status_code, 200)
            other_worker = TestClient(app)
            for path, body in [('/api/shop/b/assist', {'message':'Help me'}),
                               ('/api/public/' + self.ids[0] + '/questions', {'question':'Price?'}),
                               ('/api/public/businesses/a/questions', {'question':'Hours?'})]:
                r = other_worker.post(path, json=body, headers={'X-Forwarded-For':'203.0.113.44'})
                self.assertEqual(r.status_code, 429, r.text)
                self.assertEqual(r.headers['retry-after'], '59')
            self.assertEqual(provider.call_count, 4)

    def test_all_inquiry_routes_throttle_new_keys_and_window_expires(self):
        with patch.dict(POLICIES, {'inquiry': ((60, 5),)}), patch('backend.public_limits.time.time', return_value=7201):
            statuses = [self.client.post('/api/shop/a/inquiries', json={
                'request_key':str(uuid.uuid4()), 'contact':'audit@example.invalid', 'message':'Please help', 'consent':True}).status_code for _ in range(40)]
            self.assertEqual(statuses.count(201), 5)
            self.assertEqual(statuses.count(429), 35)
            for path in ['/api/public/' + self.ids[0] + '/inquiries', '/api/public/businesses/a/inquiries']:
                self.assertEqual(self.client.post(path, json={}).status_code, 429)
        with patch.dict(POLICIES, {'inquiry': ((60, 5),)}), patch('backend.public_limits.time.time', return_value=7261):
            r = self.client.post('/api/shop/a/inquiries', json={'request_key':str(uuid.uuid4()), 'contact':'audit@example.invalid', 'message':'Please help', 'consent':True})
            self.assertEqual(r.status_code, 201)
        with connect() as c:
            buckets = execute(c, 'SELECT * FROM public_request_limits').fetchall()
            self.assertTrue(all(b['window_start'] == 7260 for b in buckets))
            self.assertNotIn('testclient', json.dumps([dict(b) for b in buckets]))

    def test_unpublished_workspace_has_no_public_inventory_chat_or_inbox_submission(self):
        with patch('backend.showcase_ai.provider_call') as provider:
            for method, path, body in [('GET','/api/shop/b',None), ('POST','/api/shop/b/assist',{'message':'Help me'}),
                ('POST','/api/shop/b/inquiries',{'request_key':str(uuid.uuid4()), 'contact':'test@example.invalid','message':'Help','consent':True})]:
                self.assertEqual(self.client.request(method,path,json=body).status_code,404)
            provider.assert_not_called()
        self.assertEqual(self.client.get('/api/shop').json()[0]['id'], 'a')

    def test_publish_rejects_future_revision_and_retries_have_one_audit_event(self):
        self.assertEqual(self.client.post('/api/listings/' + self.ids[0] + '/publish', json={'expected_revision':2,'confirm_approval':True}).status_code,409)
        for _ in range(2):
            self.assertEqual(self.client.post('/api/listings/' + self.ids[0] + '/publish', json={'expected_revision':1,'confirm_approval':True}).status_code,200)
        card={'id':'warranty','question':'Warranty terms?','answer':'Ask staff.','status':'approved'}
        self.client.put('/api/dealer/knowledge',json={'expected_revision':0,'cards':[card]})
        for _ in range(2):
            self.assertEqual(self.client.post('/api/dealer/knowledge/publish',json={'expected_revision':1,'confirm_approval':True}).status_code,200)
        with connect() as c:
            self.assertEqual(execute(c,'SELECT COUNT(*) AS n FROM audit_events WHERE listing_id=%s',(self.ids[0],)).fetchone()['n'],1)
            self.assertEqual(execute(c,'SELECT COUNT(*) AS n FROM knowledge_events').fetchone()['n'],1)

    def test_headers_and_oversized_chunked_requests(self):
        r=self.client.get('/health')
        self.assertEqual(r.headers['x-content-type-options'],'nosniff')
        self.assertEqual(r.headers['x-frame-options'],'DENY')
        self.assertEqual(r.headers['referrer-policy'],'no-referrer')
        self.assertIn("frame-ancestors 'none'",r.headers['content-security-policy'])
        for content in [b'x'*(1024*1024+1), iter([b'x'*600000,b'y'*600000])]:
            with patch('backend.showcase_ai.provider_call') as provider:
                r=self.client.post('/api/shop/a/assist',content=content)
                self.assertEqual(r.status_code,413,r.text)
                self.assertIn('x-request-id',r.headers)
                provider.assert_not_called()
