"""Reproduced grounding, preference and stale-fallback failures. Mock providers only."""
import unittest
from unittest.mock import patch
from tests import test_shopping as fixtures
from backend.shopping import Preferences, catalog, source_list


class ShoppingHardening(unittest.TestCase):
    setUp=fixtures.Shopping.setUp
    tearDown=fixtures.Shopping.tearDown
    result=fixtures.Shopping.result
    envelope=fixtures.Shopping.envelope
    ask=fixtures.Shopping.ask

    def reply(self,text,**changes):
        refs=[s['id'] for s in source_list(catalog('a')) if s.get('listing_id')]
        return self.result(answer=[{'text':text,'source_ids':refs[:30]}],source_ids=[],recommended_ids=[],**changes)

    def test_wrong_vehicle_or_field_claims_are_withheld(self):
        for text in ['The Commuter has all-wheel drive and a diesel engine.',
                     'The Commuter has seven seats.',
                     'The Commuter costs $26,500 and the Family costs $23,500.',
                     'The Commuter is a diesel.',
                     'The Family gets 120 MPG.',
                     'The Commuter has 45 miles.',
                     'The Commuter seats are $23,500.',
                     'The Commuter has a clean title.',
                     'The Commuter and the Family both have seven seats.',
                     'The Commuter has heated seats.',
                     'The Commuter is sold.']:
            with self.subTest(text=text):
                r=self.ask(self.reply(text))
                self.assertEqual(r.status_code,503,r.text)
                self.assertNotIn(text,r.text)

    def test_correct_specs_and_personalized_subjective_pick_are_delivered(self):
        text='For your commute, I would lean toward the Commuter. It has five seats, gets 45 MPG and costs $23,500. I would test-drive it to judge cabin comfort.'
        r=self.ask(self.reply(text))
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['answer'],text)
        self.assertEqual(r.json()['answer_mode'],'ai_explanation')

    def test_server_fact_token_binds_subject_and_field_without_restricting_opinion(self):
        sources=source_list(catalog('a'),include_comparisons=False)
        source=next(s for s in sources if s['listing_id']==self.ids[0] and s['id'].endswith(':price'))
        token='S'+str(sources.index(source)+1)
        r=self.ask(self.result(answer=[{'text':'For your commute, I would pick the Commuter. [[fact:'+token+']]','source_ids':[]}],source_ids=[]))
        self.assertEqual(r.status_code,200,r.text)
        self.assertIn('2022 Example Commuter — price: $23,500.00 USD',r.json()['answer'])
        self.assertIn('I would pick',r.json()['answer'])

    def test_bad_paragraph_does_not_suppress_useful_personal_advice(self):
        good='For your night commute, I would prioritize a quiet cabin. Try the selected cars on your usual roads before deciding.'
        result=self.reply(good)
        result['answer'].append({'text':'The Commuter has seven seats.','source_ids':result['answer'][0]['source_ids']})
        r=self.ask(result)
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['answer'],good)
        self.assertEqual(r.json()['answer_mode'],'partial_ai_explanation')

    def test_removing_one_feature_cannot_erase_budget_seats_or_drivetrain(self):
        old={**Preferences().model_dump(),'budget_cents':2500000,'min_seats':5,'drivetrain':'fwd','required_features':['heated seats','roof rails']}
        for extra in ({'budget_cents':None},{'min_seats':None},{'drivetrain':'any'},{'required_features':[]}):
            changed={**old,'required_features':['roof rails'],**extra}
            r=self.ask(self.result(preferences=changed,recommended_ids=[]),message='Remove heated seats from my requirements.',preferences=old)
            self.assertEqual(r.status_code,503,r.text)
        changed={**old,'required_features':['roof rails']}
        r=self.ask(self.result(preferences=changed,recommended_ids=[]),message='Remove heated seats from my requirements.',preferences=old)
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['preferences'],changed)
        for message in ['Remove heated seats and keep my budget and five seats.',
                        'Remove heated seats and retain my FWD requirement.',
                        'Keep roof rails but remove heated seats.']:
            r=self.ask(self.result(preferences={**changed,'budget_cents':None},recommended_ids=[]),message=message,preferences=old)
            self.assertEqual(r.status_code,503,(message,r.text))

    def test_explicit_scoped_removals_and_priorities_still_work(self):
        old={**Preferences().model_dump(),'budget_cents':2500000,'min_seats':5,'drivetrain':'fwd','priorities':['fuel_economy','space']}
        for message,edit in [('Remove my budget limit.',{'budget_cents':None}),
                             ('No budget limit.',{'budget_cents':None}),
                             ('Any price is fine.',{'budget_cents':None}),
                             ('My budget is optional.',{'budget_cents':None}),
                             ('I no longer require five seats.',{'min_seats':None}),
                             ('Any drivetrain is fine; remove the FWD requirement.',{'drivetrain':'any'}),
                             ('Space is less important; remove space as a priority.',{'priorities':['fuel_economy']})]:
            r=self.ask(self.result(preferences={**old,**edit},recommended_ids=[]),message=message,preferences=old)
            self.assertEqual(r.status_code,200,(message,r.text))
            self.assertEqual(r.json()['preferences'],{**old,**edit})

    def test_failed_and_rejected_ai_cannot_return_unpublished_fallback_data(self):
        for failure in ('provider','validation'):
            with self.subTest(failure=failure):
                # Restore the fixture publication for the second case.
                self.client.post('/api/listings/'+self.ids[0]+'/publish',json={'expected_revision':1,'confirm_approval':True})
                def provider(*args):
                    self.client.post('/api/listings/'+self.ids[0]+'/unpublish')
                    if failure=='provider': raise RuntimeError('simulated outage')
                    return self.envelope(self.result(source_ids=['foreign:price']))
                with patch('backend.showcase_ai.provider_call',side_effect=provider):
                    r=self.client.post('/api/shop/a/assist',json={'message':'Which is best?','selected_ids':self.ids,'allow_factual_fallback':True})
                self.assertEqual(r.status_code,409,r.text)
                self.assertNotIn(self.ids[0],r.text)
                self.assertEqual(self.client.get('/api/public/'+self.ids[0]).status_code,404)

    def test_fallback_honors_unambiguous_budget_change_and_preserves_other_needs(self):
        old={**Preferences().model_dump(),'budget_cents':2500000,'budget_kind':'vehicle','min_seats':5,'shopping_notes':['prefer a quiet cabin']}
        with patch('backend.showcase_ai.provider_call',side_effect=RuntimeError('simulated outage')) as provider:
            r=self.client.post('/api/shop/a/assist',json={'message':'Raise my vehicle budget to $30,000','preferences':old,'selected_ids':self.ids,'allow_factual_fallback':True})
        provider.assert_called_once()
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['preferences'],{**old,'budget_cents':3000000})
        self.assertEqual(r.json()['answer_mode'],'factual_fallback')
        self.assertEqual(r.json()['comparison']['preferences']['budget_cents'],3000000)

    def test_general_advice_cannot_launder_user_budget_as_vehicle_price(self):
        result=self.result(general_advice=True,source_ids=[],recommended_ids=[],follow_up='',
            preferences={**Preferences().model_dump(),'budget_cents':2500000},
            answer=[{'text':'The Altima costs $25,000.','source_ids':[]}])
        r=self.ask(result,message='My budget is $25,000. Would you consider an Altima?',preferences={'budget_cents':2500000})
        self.assertEqual(r.status_code,503,r.text)
