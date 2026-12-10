"""Delivery contract for authenticated source references and live reply paragraphs."""
import json
import unittest
from unittest.mock import patch

from backend.shopping import Preferences, ShoppingQuestion, catalog, source_list, validate_answer
from backend.ai_rejection import Rejection
from tests import test_shopping as fixtures


class ShoppingDelivery(unittest.TestCase):
    setUp = fixtures.Shopping.setUp
    tearDown = fixtures.Shopping.tearDown
    result = fixtures.Shopping.result
    envelope = fixtures.Shopping.envelope
    ask = fixtures.Shopping.ask

    def paragraph_reply(self, *paragraphs, **changes):
        base = self.result()
        return {**base, 'answer': [{'text': text, 'source_ids': base['source_ids']} for text in paragraphs],
                'source_ids': [], **changes}

    def test_provider_uses_short_refs_but_customer_and_evidence_use_canonical_ids(self):
        sources = source_list(catalog('a'), include_comparisons=False)
        aliases = {s['id']: f'S{i+1}' for i, s in enumerate(sources)}
        price = self.result()['source_ids'][0]
        mpg = next(s['id'] for s in sources if s['listing_id'] == self.ids[0] and s['id'].endswith(':mpg_combined'))
        result = self.result(answer=[{'text': f'Its price is [[{aliases[price]}]] and its documented economy is [[{aliases[mpg]}]]. Ownership cost still needs confirmation.',
                                      'source_ids': [aliases[price]]}], source_ids=[])
        with patch('backend.showcase_ai.provider_call', return_value=self.envelope(result)) as provider:
            r = self.client.post('/api/shop/a/assist', json={'message': 'Compare for commuting'})
        self.assertEqual(r.status_code, 200, r.text)
        provider.assert_called_once()
        self.assertEqual(r.json()['answer_mode'], 'ai_explanation')
        self.assertIn('$23,500.00 USD', r.json()['answer'])
        self.assertIn('45.0 combined MPG', r.json()['answer'])
        self.assertNotIn('[[', r.json()['answer'])
        self.assertEqual(set(r.json()['source_ids']), {price, mpg})
        supplied = provider.call_args.args[1]['sources']
        self.assertTrue(all(s['id'].startswith('S') and 'sha256' not in s for s in supplied))
        self.assertFalse(any(s.get('inputs') for s in supplied))
        row = self.client.get('/api/assistant/evidence').json()[0]
        self.assertEqual(row['application_outcome'], 'accepted')
        self.assertEqual(set(row['source_ids']), {price, mpg})
        self.assertTrue(all(not s['id'].startswith('S') for s in row['source_snapshot']))

    def test_bad_numeric_prose_is_never_shown_or_recorded_as_normal_acceptance(self):
        good = 'For your commute, the published vehicle price is $23,500. Check fees with the dealer.'
        bad = self.paragraph_reply(good, 'UNVERIFIED-PROSE: The price is $9,999 and it is guaranteed safe.', follow_up='Will $9,999 work?')
        with patch('backend.showcase_ai.provider_call', return_value=self.envelope(bad)) as provider:
            r = self.client.post('/api/shop/a/assist', json={'message': 'Help me compare'})
        self.assertEqual(r.status_code, 200, r.text)
        provider.assert_called_once()
        delivered = r.json()
        self.assertEqual(delivered['answer_mode'], 'partial_ai_explanation')
        self.assertNotIn('UNVERIFIED-PROSE', delivered['answer'])
        self.assertNotIn('$9,999', delivered['answer'] + delivered['follow_up'])
        self.assertNotIn('guaranteed safe', delivered['answer'])
        self.assertEqual(delivered['answer'], good)
        self.assertEqual(delivered['follow_up'], '')
        row = self.client.get('/api/assistant/evidence').json()[0]
        self.assertEqual(row['provider_outcome'], 'succeeded')
        self.assertEqual(row['application_outcome'], 'accepted_with_limits')
        self.assertEqual(row['rejection']['reason'], 'unsupported_number')
        self.assertTrue(row['source_ids'])
        self.assertNotIn('UNVERIFIED-PROSE', json.dumps(row))

    def test_limited_turn_keeps_validated_needs_for_a_real_followup_path(self):
        old = {**Preferences().model_dump(), 'budget_cents': 2500000, 'budget_kind': 'vehicle', 'min_seats': 5}
        new = {**old, 'budget_cents': 3000000}
        first = self.ask(self.paragraph_reply('The published asking price is $23,500.', 'It costs $99,999 in total.', preferences=old), message='My vehicle budget is $25,000. I need five seats.', selected_ids=self.ids)
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first.json()['answer_mode'], 'partial_ai_explanation')
        self.assertEqual(first.json()['preferences'], old)
        second = self.ask(self.paragraph_reply('The published price is $23,500. The higher budget leaves room to consider the other car.', preferences=new), message='Raise my vehicle budget to $30,000; retain five seats.', preferences=first.json()['preferences'], selected_ids=self.ids, history=[{'role': 'assistant', 'content': first.json()['answer']}])
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(second.json()['answer_mode'], 'ai_explanation')
        self.assertEqual(second.json()['preferences'], new)
        self.assertEqual(second.json()['comparison']['price_difference_cents'], 300000)
        self.assertEqual(second.json()['comparison']['preferences'], new)
        self.assertEqual(self.client.get('/api/diagnostics').json()['ai_calls_used'], 2)

    def test_numeric_recovery_does_not_bypass_scope_preferences_or_stale_checks(self):
        for change in ({'source_ids': ['foreign:r1:price']}, {'recommended_ids': ['foreign']}, {'preferences': {**Preferences().model_dump(), 'min_seats': 12}}):
            with self.subTest(change=change):
                self.assertEqual(self.ask(self.paragraph_reply('The listing shows $23,500.', 'It costs $99,999.', **change)).status_code, 503)
        bad = self.envelope(self.paragraph_reply('The listing shows $23,500.', 'It costs $99,999.'))
        def unpublish(*args):
            self.client.post('/api/listings/' + self.ids[0] + '/unpublish')
            return bad
        with patch('backend.showcase_ai.provider_call', side_effect=unpublish):
            r = self.client.post('/api/shop/a/assist', json={'message': 'Help me compare'})
        self.assertEqual(r.status_code, 409)
        row = self.client.get('/api/assistant/evidence').json()[0]
        self.assertEqual(row['application_outcome'], 'stale_source')
        self.assertEqual(row['source_ids'], [])

    def test_unknown_source_tokens_and_literal_cross_unit_claims_are_not_approved(self):
        withheld=self.ask(self.paragraph_reply('Its price is [[S9999]].'))
        self.assertEqual(withheld.status_code,503,withheld.text)
        self.assertNotIn('answer',withheld.json())
        self.assertNotIn('S9999',withheld.text)
        data = catalog('a'); sources = source_list(data)
        refs = [s['id'] for s in sources if s['listing_id'] == self.ids[0] and s['id'].endswith((':price', ':mpg_combined'))]
        with self.assertRaises(Rejection):
            validate_answer(self.result(answer='Its price is $45.', source_ids=refs), data, ShoppingQuestion(message='Compare'), sources)

    def test_total_budget_with_unknown_fees_is_not_reported_as_a_match(self):
        prefs = {**Preferences().model_dump(), 'budget_cents': 3000000, 'budget_kind': 'total'}
        r = self.ask(self.paragraph_reply('The total cost remains unconfirmed because fees are missing.', 'The total price is $99,999.', preferences=prefs, recommended_ids=[]), message='My total budget is $30,000 including fees.', selected_ids=self.ids)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()['matches'], [])
        self.assertNotIn('Meets your recorded hard requirements', r.json()['answer'])
        self.assertIn('unconfirmed', r.json()['answer'])

    def test_known_inline_and_grouped_citations_do_not_require_duplicate_declarations(self):
        sources=source_list(catalog('a'))
        seat=next(s for s in sources if s['listing_id']==self.ids[0] and s['id'].endswith(':seats'))
        price=next(s for s in sources if s['id']==self.result()['source_ids'][0])
        aliases={s['id']:f'S{i+1}' for i,s in enumerate(sources)}
        for citation in [f"[{aliases[seat['id']]}]", f"[{aliases[seat['id']]}, {aliases[price['id']]}]", f"[[{aliases[seat['id']]}; {aliases[price['id']]}]]", f"[{seat['id']}]"]:
            with self.subTest(citation=citation):
                r=self.ask(self.result(answer='It has five seats '+citation+'.'))
                self.assertEqual(r.status_code,200,r.text)
                self.assertEqual(r.json()['answer_mode'],'ai_explanation')
                self.assertIn(seat['id'],r.json()['source_ids'])
                self.assertNotIn(citation,r.json()['answer'])

    def test_known_knowledge_citation_is_not_mistaken_for_a_missing_scalar_value(self):
        card={'id':'policy','question':'What warranty applies?','answer':'Ask staff for the written warranty policy.','status':'approved','source_note':'Reviewed','reason':''}
        self.client.put('/api/dealer/knowledge',json={'expected_revision':0,'cards':[card]})
        self.client.post('/api/dealer/knowledge/publish',json={'expected_revision':1,'confirm_approval':True})
        sources=source_list(catalog('a'), include_comparisons=False)
        source=next(s for s in sources if s['id'].startswith('knowledge:'))
        alias='S'+str(sources.index(source)+1)
        r=self.ask(self.result(answer=f'Ask staff for the written warranty policy [[{alias}]].'))
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['answer_mode'],'ai_explanation')
        self.assertIn(source['id'],r.json()['source_ids'])

    def test_failed_inline_source_preserves_reason_without_approving_foreign_evidence(self):
        with patch('backend.showcase_ai.provider_call',return_value=self.envelope(self.paragraph_reply('Ask the dealer to confirm warranty terms.', 'UNVERIFIED: This has a warranty [[S9999]].'))) as provider:
            r=self.client.post('/api/shop/a/assist',json={'message':'Help me compare','selected_ids':self.ids})
        self.assertEqual(r.status_code,200,r.text);provider.assert_called_once()
        self.assertEqual(r.json()['answer_mode'],'partial_ai_explanation')
        self.assertNotIn('UNVERIFIED',r.json()['answer'])
        row=self.client.get('/api/assistant/evidence').json()[0]
        self.assertEqual(row['application_outcome'],'accepted_with_limits')
        self.assertEqual(row['rejection'],{'stage':'sources','reason':'unapproved_source','field':'answer','source_id':None})
        self.assertTrue(row['source_ids']);self.assertFalse(any('9999' in ref for ref in row['source_ids']))
        # The same failed inline reference cannot rescue a foreign declaration,
        # a fabricated need, or an over-budget recommendation.
        for change in ({'source_ids':['foreign:price']}, {'preferences':{**Preferences().model_dump(),'min_seats':12}}, {'recommended_ids':[self.ids[1]],'preferences':{**Preferences().model_dump(),'budget_cents':2500000,'budget_kind':'vehicle'}}):
            message='My vehicle budget is $25,000.' if 'budget_cents' in change.get('preferences',{}) else 'Help me compare'
            self.assertEqual(self.ask(self.result(answer='[[S9999]]',**change),message=message).status_code,503)


    def test_general_vehicle_opinion_is_generated_without_inventory_claims(self):
        answer = 'I would lean toward the Camry for a daily driver. A comparable Altima is worth considering if the specific car is in better condition or better fits your budget.'
        model_reply = self.result(general_advice=True, answer=[{'text': answer, 'source_ids': []}],
                                  source_ids=[], recommended_ids=[], follow_up='Which Nissan model are you considering?')
        with patch('backend.showcase_ai.provider_call', return_value=self.envelope(model_reply)) as provider:
            response = self.client.post('/api/shop/a/assist', json={
                'message': 'Which car is better, Toyota Camry or a Nissan car?'
            })
        provider.assert_called_once()
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['answer_mode'], 'general_ai_advice')
        self.assertEqual(response.json()['answer'], answer)
        self.assertEqual(response.json()['sources'], [])

        for invented in ('We have one in stock.', 'The Altima costs $22,000.'):
            reply = {**model_reply, 'answer': [{'text': invented, 'source_ids': []}]}
            self.assertEqual(self.ask(reply, message='Would you take an Altima?').status_code, 503)

    def test_comparison_and_fuel_economy_support_four_selected_vehicles(self):
        ids = self.ids.copy()
        for facts in ({'model': 'Electric', 'mpg_combined': None, 'mpge_combined': 120},
                      {'model': 'Unknown Economy', 'mpg_combined': None}):
            result = self.client.post('/api/listings', json={'facts': {**self.facts, **facts}})
            self.assertEqual(result.status_code, 201, result.text)
            lid = result.json()['id']
            self.assertEqual(self.client.post('/api/listings/' + lid + '/publish',
                json={'expected_revision': 1, 'confirm_approval': True}).status_code, 200)
            ids.append(lid)
        comparison = self.client.post('/api/shop/a/compare', json={'listing_ids': ids})
        self.assertEqual(comparison.status_code, 200, comparison.text)
        self.assertEqual(len(comparison.json()['listings']), 4)
        with patch('backend.showcase_ai.provider_call', side_effect=AssertionError('No AI needed for MPG')):
            response = self.client.post('/api/shop/a/assist', json={
                'selected_ids': ids, 'message': 'Which one has better MPG?'
            })
        self.assertEqual(response.json()['answer_mode'], 'calculated')
        self.assertIn('Top combined MPG', response.json()['answer'])
        self.assertIn('120', response.json()['answer'])
        self.assertIn('No published fuel economy for 2022 Example Unknown Economy', response.json()['answer'])

    def test_open_ended_preferences_survive_followups_and_can_be_revised(self):
        first_message = 'I work night shifts and prefer a quiet cabin.'
        first_prefs = {**Preferences().model_dump(), 'shopping_notes': ['work night shifts', 'prefer a quiet cabin']}
        first_reply = self.result(general_advice=True, preferences=first_prefs, recommended_ids=[], source_ids=[],
            answer=[{'text': 'I would prioritize a comfortable, quiet daily driver for the trip home. A test drive on your usual roads would help you judge cabin noise.', 'source_ids': []}],
            follow_up='Is parking space a concern?')
        first = self.ask(first_reply, message=first_message)
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first.json()['preferences']['shopping_notes'], first_prefs['shopping_notes'])

        second_message = 'I also carry bulky camera equipment on weekends.'
        second_prefs = {**first_prefs, 'shopping_notes': first_prefs['shopping_notes'] + ['carry bulky camera equipment']}
        second_reply = {**first_reply, 'preferences': second_prefs, 'follow_up': '',
            'answer': [{'text': 'That shifts my preference toward a quiet hatchback or wagon. It could make loading camera equipment easier while still working for your night commute.', 'source_ids': []}]}
        with patch('backend.showcase_ai.provider_call', return_value=self.envelope(second_reply)) as provider:
            second = self.client.post('/api/shop/a/assist', json={
                'message': second_message, 'preferences': first.json()['preferences'],
                'history': [{'role': 'user', 'content': first_message},
                            {'role': 'assistant', 'content': first.json()['answer']}],
            })
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(second.json()['preferences']['shopping_notes'], second_prefs['shopping_notes'])
        payload = provider.call_args.args[1]
        self.assertEqual(payload['preferences']['shopping_notes'], first_prefs['shopping_notes'])
        self.assertEqual(payload['history'][0]['content'], first_message)
        # The notes preserve the user's words after old messages leave the window.
        third_prefs = {**second_prefs, 'shopping_notes': ['prefer a quiet cabin', 'carry bulky camera equipment']}
        third_reply = {**second_reply, 'preferences': third_prefs}
        third = self.ask(third_reply, message='I no longer work nights.', preferences=second.json()['preferences'])
        self.assertEqual(third.status_code, 200, third.text)
        self.assertEqual(third.json()['preferences']['shopping_notes'], third_prefs['shopping_notes'])
        self.assertIsNone(third.json()['preferences']['min_seats'])

        invented = {**third_reply, 'preferences': {**third_prefs, 'shopping_notes': ['has three children']}}
        rejected = self.ask(invented, message='What would you pick?', preferences=third_prefs)
        self.assertEqual(rejected.status_code, 503, rejected.text)

    def test_general_advice_can_use_customer_numbers_and_model_names(self):
        reply = self.result(general_advice=True, source_ids=[], recommended_ids=[],
            preferences={**Preferences().model_dump(), 'budget_cents': 2500000},
            answer=[{'text': 'For your budget of $25,000, I would consider a used CX-5 if you value practicality. Compare the specific cars and service records before deciding.', 'source_ids': []}],
            follow_up='')
        response = self.ask(reply, message='I have $25,000 and am looking at a CX-5.',
                            preferences={**Preferences().model_dump(), 'budget_cents': 2500000})
        self.assertEqual(response.status_code, 200, response.text)
        unsupported = {**reply, 'answer': [{'text': 'That CX-5 gets 99 MPG.', 'source_ids': []}]}
        self.assertEqual(self.ask(unsupported, message='I have $25,000 and am looking at a CX-5.').status_code, 503)
