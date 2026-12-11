"""Offline customer-chat coverage for every subset of both sample catalogs."""
import itertools
import unittest
from unittest.mock import patch

from backend.business_qa import safe_question
from backend.shopping import catalog
from scripts.sample_inventory import example_vehicles
from scripts.seed_second_dealership import BUSINESS_ID, seed
from tests import test_shopping as fixtures


class ShowcaseChatSelections(unittest.TestCase):
    setUp = fixtures.Shopping.setUp
    tearDown = fixtures.Shopping.tearDown
    envelope = fixtures.Shopping.envelope

    def test_screenshot_followup_reaches_ai_for_every_sample_selection(self):
        for facts in example_vehicles():
            result = self.client.post('/api/listings', json={'facts': facts, 'description': 'Sample listing'})
            self.assertEqual(result.status_code, 201, result.text)
            result = self.client.post('/api/listings/' + result.json()['id'] + '/publish',
                                      json={'expected_revision': 1, 'confirm_approval': True})
            self.assertEqual(result.status_code, 200, result.text)
        seed()
        self.assertEqual(len(catalog(BUSINESS_ID)['listings']), 2)
        history = [
            {'role': 'user', 'content': 'which car has better mpg?'},
            {'role': 'assistant', 'content': 'Top combined MPG: 2022 Honda Accord Hybrid EX-L at 47. '
             '2022 Honda Accord Hybrid EX-L: 47, 2022 Subaru Outback Premium: 29 MPG.'},
        ]
        for business in ('a', BUSINESS_ID):
            ids = [row['id'] for row in catalog(business)['listings']]
            # Use the four showcase listings, without the two generic fixture cars.
            ids = [i for i in ids if i not in self.ids]
            self.assertEqual(len(ids), 4 if business == 'a' else 2)
            for size in range(len(ids) + 1):
                for selection in itertools.combinations(ids, size):
                    with self.subTest(business=business, selection=selection):
                        with patch('backend.showcase_ai.provider_call', return_value=self.envelope(
                                {'answer': 'I would compare traction and ground clearance for your trails.'})) as provider:
                            result = self.client.post(f'/api/shop/{business}/assist', json={
                                'message': 'I like going off-roading. What should I choose?',
                                'history': history, 'selected_ids': selection, 'conversational': True,
                            })
                        self.assertEqual(result.status_code, 200, result.text)
                        self.assertEqual(result.json()['answer_mode'], 'conversational_ai_advice')
                        provider.assert_called_once()
                        sent = {row['id'] for row in provider.call_args.args[1]['inventory']}
                        self.assertEqual(sent, set(selection) if selection else
                                         {row['id'] for row in catalog(business)['listings']})

    def test_mpg_history_is_allowed_but_contact_details_are_still_blocked(self):
        self.assertTrue(safe_question('The Accord gets 47. 2022 Subaru Outback gets 29 MPG.'))
        for text in ('Call +1 (212) 555-0199', 'My number is 2125550199', 'Call 555-0199',
                     'Reach me at me@example.com', 'password private'):
            self.assertFalse(safe_question(text), text)
