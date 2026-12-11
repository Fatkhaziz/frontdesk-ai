"""Natural comparison references, replayed without paid requests."""
import unittest
from backend.inventory_claims import check_inventory_claims
from backend.ai_rejection import Rejection
from backend.shopping import source_list

class ChatReferences(unittest.TestCase):
    def setUp(self):
        self.data={'listings':[
            {'id':'civic','revision':1,'facts':{'year':2020,'make':'Honda','model':'Civic Hatchback EX','price':1890000,'mileage':58000,'seats':5,'mpg_combined':34,'availability':'available'}},
            {'id':'accord','revision':1,'facts':{'year':2022,'make':'Honda','model':'Accord Hybrid','price':2350000,'mileage':42000,'seats':5,'mpg_combined':44,'availability':'available'}}],
            'knowledge':[],'knowledge_revision':None,'profile':None,'profile_revision':None}
        self.sources=source_list(self.data)
        self.allowed={s['id']:s for s in self.sources}
        self.refs=[s['id'] for s in self.sources if s.get('listing_id')]
    def check(self,text):
        return check_inventory_claims(text,self.data,self.refs,self.allowed,'answer')
    def test_short_model_names_bind_to_their_own_specs(self):
        self.check('The Civic costs $18,900 and gets 34 MPG. The Accord gets 44 MPG.')
    def test_leading_pronoun_keeps_previous_subject_before_new_name(self):
        self.check('The Civic Hatchback EX is my pick. It costs $18,900 compared with the Accord Hybrid at $23,500.')
    def test_short_name_and_pronoun_do_not_allow_swapped_values(self):
        for text in ['The Civic costs $23,500.', 'The Civic Hatchback EX is my pick. It costs $23,500 compared with the Accord Hybrid at $18,900.']:
            with self.subTest(text=text),self.assertRaises(Rejection): self.check(text)
    def test_parenthesized_make_model_and_specs(self):
        self.check('Honda Civic ($18,900, 34 MPG) suits a smaller budget; Honda Accord ($23,500, 44 MPG) favors economy.')

    def test_more_than_thirty_approved_sources_can_support_larger_selection(self):
        from copy import deepcopy
        from backend.shopping import ShoppingQuestion, Preferences
        from backend.shopping_delivery import validate_delivery
        data=deepcopy(self.data)
        for i in range(4):
            car=deepcopy(data['listings'][0]);car['id']='extra'+str(i)
            car['facts']['model']='Option '+str(i)
            data['listings'].append(car)
        sources=source_list(data)
        refs=[s['id'] for s in sources if s.get('listing_id')]
        self.assertGreater(len(refs),30)
        result={'preferences':Preferences().model_dump(),
                'answer':[{'text':'For everyday driving, I would test-drive the selected options and prioritize comfort.', 'source_ids':refs}],
                'source_ids':[], 'recommended_ids':[], 'follow_up':'What matters most to you?'}
        delivered=validate_delivery(result,data,ShoppingQuestion(message='Which should I buy?'),sources)
        self.assertEqual(delivered['answer_mode'],'ai_explanation')
        self.assertEqual(set(delivered['source_ids']),set(refs))
        result['answer'][0]['source_ids'].append('listing:other-business:r1:price')
        with self.assertRaises(Rejection):
            validate_delivery(result,data,ShoppingQuestion(message='Which should I buy?'),sources)
