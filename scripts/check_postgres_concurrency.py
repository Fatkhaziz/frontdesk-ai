"""Concurrent production-SQL regressions. Disposable loopback CI database only."""
import json
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from urllib.parse import urlsplit


def main():
    if os.getenv('FRONTDESK_EPHEMERAL_POSTGRES') != '1' or urlsplit(os.getenv('DATABASE_URL', '')).hostname not in ('127.0.0.1', 'localhost'):
        raise RuntimeError('Only the explicitly marked disposable loopback CI database is allowed')
    os.environ.update(QUESTION_MODE='demo', DRAFT_AI_ENABLED='0', XAI_API_KEY='', XAI_MODEL='')
    from fastapi.testclient import TestClient
    from backend.main import app, identity
    from backend.db import connect, execute
    from backend.public_limits import POLICIES
    business = 'concurrency-' + str(uuid.uuid4())
    with connect() as c:
        execute(c,'INSERT INTO businesses VALUES(%s,%s)',(business,'Synthetic concurrency fixture'))
    app.dependency_overrides[identity] = lambda: {'business_id':business,'subject':'synthetic-owner','role':'owner'}
    client=TestClient(app)
    def together(fn, count=12):
        from threading import Barrier
        ready=Barrier(count)
        def invoke(_):
            ready.wait(timeout=20)
            return fn()
        with ThreadPoolExecutor(max_workers=count) as pool:
            return list(pool.map(invoke,range(count)))
    try:
        facts={'make':'Example','model':'Concurrency','year':2022,'price':2350000,'mileage':12000}
        lid=client.post('/api/listings',json={'facts':facts}).json()['id']
        publication={'expected_revision':1,'confirm_approval':True}
        replies=together(lambda: client.post('/api/listings/'+lid+'/publish',json=publication))
        assert all(r.status_code==200 for r in replies),[(r.status_code,r.text) for r in replies]
        with connect() as c:
            assert execute(c,'SELECT COUNT(*) AS n FROM audit_events WHERE listing_id=%s',(lid,)).fetchone()['n']==1
        with patch.dict(POLICIES, {'ai':((60,1000),),'inquiry':((60,1000),)}):
            body={'request_key':str(uuid.uuid4()),'message':'Synthetic follow-up','contact':'ci@example.invalid'}
            replies=together(lambda:client.post('/api/public/'+lid+'/inquiries',json=body))
            assert all(r.status_code==201 for r in replies),[(r.status_code,r.text) for r in replies]
            assert len({r.json()['id'] for r in replies})==1
            other={**body,'message':'Different details'}
            assert client.post('/api/public/'+lid+'/inquiries',json=other).status_code==409
            shopping={**body,'request_key':str(uuid.uuid4()),'consent':True,'listing_ids':[lid]}
            replies=together(lambda:client.post('/api/shop/'+business+'/inquiries',json=shopping))
            assert all(r.status_code==201 for r in replies),[(r.status_code,r.text) for r in replies]
            assert len({r.json()['id'] for r in replies})==1
        card={'id':'policy','question':'Warranty?','answer':'Ask staff.','status':'approved'}
        assert client.put('/api/dealer/knowledge',json={'expected_revision':0,'cards':[card]}).status_code==200
        replies=together(lambda:client.post('/api/dealer/knowledge/publish',json=publication))
        assert all(r.status_code==200 for r in replies)
        with connect() as c:
            assert execute(c,'SELECT COUNT(*) AS n FROM knowledge_events WHERE business_id=%s',(business,)).fetchone()['n']==1
            # Fresh visitor/window for a real concurrent throttle check.
            execute(c,'DELETE FROM public_request_limits')
        with patch.dict(POLICIES, {'inquiry':((60,5),)}):
            replies=together(lambda:client.post('/api/shop/'+business+'/inquiries',json={**shopping,'request_key':str(uuid.uuid4())}))
            assert sum(r.status_code==201 for r in replies)==5,[(r.status_code,r.text) for r in replies]
            assert sum(r.status_code==429 for r in replies)==7
        with connect() as c:
            execute(c,'DELETE FROM public_request_limits')
        with patch.dict(POLICIES, {'ai':((60,4),)}):
            replies=together(lambda:client.post('/api/public/'+lid+'/questions',json={'question':'Price?'}))
            assert sum(r.status_code==200 for r in replies)==4,[(r.status_code,r.text) for r in replies]
            assert sum(r.status_code==429 for r in replies)==8
        # Publication versus editing must either publish exactly r1 or reject stale r1.
        def race():
            other_lid=client.post('/api/listings',json={'facts':facts,'description':'revision one'}).json()['id']
            def action(index):
                if index==0:
                    return client.post('/api/listings/'+other_lid+'/publish',json=publication)
                return client.patch('/api/listings/'+other_lid,json={'facts':{**facts,'price':2450000},'description':'revision two','expected_revision':1})
            with ThreadPoolExecutor(max_workers=2) as pool:
                pub, edit=list(pool.map(action,range(2)))
            assert edit.status_code==200 and pub.status_code in (200,409)
            if pub.status_code==200:
                public=client.get('/api/public/'+other_lid).json()
                assert public['revision']==1 and public['facts']['price']==2350000 and public['description']=='revision one'
        for _ in range(10): race()
        print('PASS: PostgreSQL concurrent publication/editing, single audit events, inquiry retries/conflicts and shared throttling. Isolated data; no AI calls.')
    finally:
        app.dependency_overrides.clear()


if __name__=='__main__':main()
