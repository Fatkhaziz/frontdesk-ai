import unittest
from scripts.evaluate_shopping import evaluate


class ShopperEvaluation(unittest.TestCase):
    def test_frozen_offline_conversations(self):
        result=evaluate()
        self.assertTrue(result['passed'])
        self.assertGreaterEqual(result['conversations'],30)
        self.assertGreaterEqual(result['turns'],60)
