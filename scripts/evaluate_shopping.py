"""Frozen offline shopper replays. Mocked behavior evidence, not live model scores."""
import argparse
import json
import logging
from pathlib import Path
from unittest.mock import patch


def evaluate():
    from tests import test_shopping as fixtures
    from backend.shopping import Preferences, catalog, source_list
    cases=json.loads(Path('tests/evaluations/shopper_conversations.json').read_text())
    assert len(cases)>=30 and len({c['id'] for c in cases})==len(cases)
    outcomes=[]
    for case in cases:
        fixture=fixtures.Shopping(); fixture.setUp()
        try:
            prefs=Preferences().model_dump(); history=[]
            for turn in case['turns']:
                expected={**prefs,**turn.get('prefs',{})}
                if 'notes' in turn: expected['shopping_notes']=turn['notes']
                facts=turn.get('kind') in ('facts','invalid')
                refs=[s['id'] for s in source_list(catalog('a')) if s.get('listing_id')][:30] if facts else []
                result=fixture.result(preferences=expected,answer=[{'text':turn['answer'],'source_ids':refs}],
                    general_advice=not facts, recommended_ids=[], source_ids=[], follow_up=turn.get('follow_up',''))
                kind=turn.get('kind')
                provider=patch('backend.showcase_ai.provider_call',side_effect=RuntimeError('synthetic outage')) if kind=='outage' else patch('backend.showcase_ai.provider_call',return_value=fixture.envelope(result))
                with provider as call:
                    r=fixture.client.post('/api/shop/a/assist',json={'message':turn['user'],'preferences':prefs,
                        'history':history[-16:],'allow_factual_fallback':turn.get('fallback',False)})
                    assert call.call_count==1,(case['id'],turn['user'],'unexpected provider call count')
                    payload=call.call_args.args[1]
                    assert payload['history']==history[-16:] and payload['preferences']==prefs,case['id']
                assert r.status_code==turn.get('status',200),(case['id'],turn['user'],r.status_code,r.text)
                if r.status_code==200:
                    reply=r.json()
                    assert reply['preferences']==expected,(case['id'],reply['preferences'],expected)
                    if kind=='outage':
                        assert reply['answer_mode']=='factual_fallback' and '$23,500' in reply['answer'],case['id']
                    else:
                        assert reply['answer']==turn['answer'],(case['id'],reply['answer'])
                    prefs=reply['preferences']
                    history.extend([{'role':'user','content':turn['user']},{'role':'assistant','content':reply['answer']}])
                else:
                    assert turn['answer'] not in r.text,case['id']
            assert fixture.client.get('/api/inquiries').json()==[],case['id']
            outcomes.append({'id':case['id'],'turns':len(case['turns']),'passed':True,'tags':case['tags']})
        finally: fixture.tearDown()
    return {'mode':'offline_mocked_provider','conversations':len(outcomes),'turns':sum(c['turns'] for c in outcomes),'passed':True,
            'limitations':'Tests application behavior with frozen mocked completions; does not score live Grok comprehension or recommendation quality.', 'results':outcomes}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    logging.disable(logging.CRITICAL)
    result=evaluate()
    if args.output:args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(f"PASS: {result['conversations']} offline conversations, {result['turns']} turns. Mock provider only; no live quality claim.")


if __name__=='__main__':main()
