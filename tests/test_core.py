import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from fusion import rrf
from terms import expand

class RetrievalTest(unittest.TestCase):
    def test_fusion(self):
        ranking, scores = rrf([3, 2], [4, 2])
        self.assertEqual(ranking, [2, 3, 4])
        self.assertAlmostEqual(scores[2], 2 / 62)

    def test_model_specific(self):
        raw = '升速时过流'
        identity = lambda model, text: text
        changed, trace, warning = expand('FR-D800', raw, identity)
        self.assertEqual(changed, '加速中过电流切断')
        self.assertTrue(trace)
        self.assertFalse(warning)
        self.assertEqual(expand('DEMO', raw, identity)[0], raw)

    def test_negation(self):
        raw = '没有升速时过流'
        self.assertEqual(expand('FR-D800', raw, None), (raw, [], ''))

if __name__ == '__main__':
    unittest.main()
