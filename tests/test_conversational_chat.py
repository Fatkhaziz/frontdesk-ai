"""Conversational transport and boundaries, with no paid provider calls."""
import unittest
from unittest.mock import patch
from tests import test_shopping as fixtures
from backend.shopping import Preferences

class ConversationalChat(unittest.TestCase):
    setUp=fixtures.Shopping.setUp
    tearDown=fixtures.Shopping.tearDown
    envelope=fixtures.Shopping.envelope

    def send(self,answer,message='Which car should I choose?',**kwargs):
        response={'answer':answer,'follow_up':'What kind of driving do you do?', 'recommended_ids':[], 'source_ids':[]}
        with patch('backend.showcase_ai.provider_call',return_value=self.envelope(response)) as provider:
            r=self.client.post('/api/shop/a/assist',json={'message':message,'selected_ids':self.ids,'conversational':True,**kwargs})
        return r,provider

    def test_varied_subjective_questions_are_not_prose_validated(self):
        for question,answer in [
            ('I like going off-roading. Which car should I choose?','For rough trails I would favor ground clearance and traction. These sedans are a compromise; tell me whether you mean gravel roads or technical trails.'),
            ('I am single and like sporty cars.','I would prioritize steering feel and a test drive rather than infer your budget or seating needs.'),
            ('Which is more reliable?','General model reputation cannot establish the maintenance history of this used car. I would compare service records and arrange an inspection.'),
            ('Which car has better MPG?','The Commuter would be my pick for commuting. Let us weigh fuel economy against your other priorities.')]:
            with self.subTest(question=question):
                r,p=self.send(answer,question)
                self.assertEqual(r.status_code,200,r.text)
                self.assertEqual(r.json()['answer'],answer)
                self.assertEqual(r.json()['answer_mode'],'conversational_ai_advice')
                p.assert_called_once()

    def test_new_advice_is_not_rejected_for_general_numeric_knowledge(self):
        r,_=self.send('A 4x4 can help with traction, but tires, clearance and terrain matter too.')
        self.assertEqual(r.status_code,200,r.text)

    def test_followup_history_is_sent_and_explicit_budget_changes_are_preserved(self):
        old={**Preferences().model_dump(),'budget_cents':2500000,'min_seats':5}
        history=[{'role':'user','content':'I need five seats.'},{'role':'assistant','content':'What else matters?'}]
        r,p=self.send('I would reconsider the lower-priced option for your revised budget.',
                      'Lower my vehicle budget to $20,000.',preferences=old,history=history)
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(r.json()['preferences']['budget_cents'],2000000)
        self.assertEqual(r.json()['preferences']['min_seats'],5)
        self.assertEqual(p.call_args.args[1]['history'],history)

    def test_foreign_selection_never_reaches_provider(self):
        with patch('backend.showcase_ai.provider_call') as p:
            r=self.client.post('/api/shop/b/assist',json={'message':'Which car?','selected_ids':self.ids,'conversational':True})
        self.assertEqual(r.status_code,404)
        p.assert_not_called()

    def test_legacy_tokens_resolve_and_unknown_citation_paragraph_is_withheld(self):
        from backend.shopping import catalog,source_list,ShoppingQuestion
        from backend.conversational_chat import validate_conversation
        data=catalog('a');sources=source_list(data)
        n=next(i+1 for i,s in enumerate(sources) if s['id'].endswith(':price'))
        result={'answer':[{'text':'The listed price is [[S'+str(n)+']].','source_ids':[]},
                          {'text':'An unverified warranty [[S9999]].','source_ids':[]}],
                'follow_up':'','source_ids':[],'recommended_ids':[]}
        reply=validate_conversation(result,data,ShoppingQuestion(message='Help me choose'),sources)
        self.assertNotIn('[[',reply['answer'])
        self.assertNotIn('warranty',reply['answer'])
        self.assertEqual(reply['answer_mode'],'partial_ai_explanation')
