import math
import unittest

from diagnostics import modes


class Modes(unittest.TestCase):
    def test_three_nearly_equivalent_models(self):
        result = modes([(str(i),2,7) for i in range(180)], 2)
        candidates = result["candidates"]
        self.assertEqual(len(candidates), 3)
        self.assertLess(max(c["log_likelihood"] for c in candidates) -
                        min(c["log_likelihood"] for c in candidates), 1e-6)
        for c in candidates:
            self.assertAlmostEqual(sum(c["predictions"]), 1)
            self.assertAlmostEqual(c["predictions"][0], c["p"][0]**2)
        for outcome in result["outcomes"]:
            spread = outcome["maximum"]-outcome["minimum"]
            if outcome["total"] == 7:
                self.assertLess(spread, 1e-6)
                self.assertEqual(outcome["training_count"], 180)
            if outcome["total"] == 2:
                self.assertGreater(spread, .2)
                self.assertEqual(outcome["training_count"], 0)

    def test_single_rolls_identified(self):
        result = modes([(str(i),1,i) for i in range(1,7)], 1)
        self.assertEqual(len(result["candidates"]), 1)
        self.assertEqual(len(result["candidates"][0]["starts"]), 6)
