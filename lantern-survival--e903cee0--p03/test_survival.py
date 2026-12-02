import io
import itertools
import unittest
from statistics import mean

from experiment import cohort, observe, truth
from naive import read_observations
from survival import estimate


class SurvivalChecks(unittest.TestCase):
    def test_hand_integral_and_tie_order(self):
        data = [(2, 1), (2, 0), (4, 1), (6, 0)]
        for order in itertools.permutations(data):
            result = estimate(order, 5)
            self.assertEqual(result["km"], 2 + 2 * 0.75 + 0.375)
            self.assertEqual(result["risk_table"][1]["at_risk"], 2)
            self.assertEqual(result["complete_case"], 3)
            self.assertEqual(result["censor_as_event"], 3.25)

    def test_unsupported_and_extinct_tails(self):
        self.assertIsNone(estimate([(2, 0), (3, 0)], 5)["km"])
        self.assertIsNone(estimate([(2, 0), (3, 0)], 5)["complete_case"])
        self.assertEqual(estimate([(2, 0), (3, 0)], 3)["km"], 3)
        self.assertEqual(estimate([(2, 1), (3, 1)], 5)["km"], 2.5)
        self.assertEqual(estimate([(0, 1), (3, 1)], 5)["km"], 1.5)

    def test_complete_information_identity(self):
        records = cohort(100, 917)
        for horizon in (1, 5, 12):
            expected = mean(min(t, horizon) for t, _, _ in records)
            for regime in ("full", "day12"):
                result = estimate(observe(records, regime), horizon)
                self.assertAlmostEqual(result["km"], expected)
                self.assertAlmostEqual(result["censor_as_event"], expected)

    def test_geometric_truth_by_tail_sum(self):
        expected = sum((0.65**day + 0.94**day)/2 for day in range(12))
        self.assertAlmostEqual(truth(12), expected)

    def test_input_validation(self):
        for text in ("", "time,event\n", "time,event\n-1,0", "time,event\n1,2",
                     "time,event\n1.5,0", "time,event\n1,1,0"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_observations(io.StringIO(text))


if __name__ == "__main__":
    unittest.main()
