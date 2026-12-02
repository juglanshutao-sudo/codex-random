"""Boundary tests and direct checks independent of the optimized votes and score routines."""
import itertools
import json
import random
import unittest
from pathlib import Path

from experiment import mixture_example
from learning import asls_threshold, fit
from run import demo
from stopping import odds_threshold, optimal_value, suffix_scores


class StudyTests(unittest.TestCase):
    def test_asls_low_counts(self):
        for bits in ([0], [1], [0, 1, 0], [0, 0, 0]):
            self.assertEqual(asls_threshold(bits), 0)

    def test_asls_strictly_after_second_last(self):
        self.assertEqual(asls_threshold([1, 0, 1, 1, 0]), 3)
        self.assertEqual(asls_threshold([1, 1]), 1)

    def test_exact_odds_crossing(self):
        self.assertEqual(odds_threshold([0.5] + [1/16]*15), 1)
        self.assertEqual(odds_threshold([0.4, 0.5]), 1)
        self.assertEqual(odds_threshold([0.4, 1.0, 0.1]), 1)
        self.assertEqual(odds_threshold([1.0, 1.0]), 1)
        self.assertEqual(odds_threshold([0, 0]), 0)

    def test_zero_and_one(self):
        self.assertEqual(suffix_scores([0]*3), ([0]*3, 1))
        self.assertEqual(suffix_scores([1]*3), ([0, 0, 1], 0))
        self.assertEqual(optimal_value([0, 1, 0]), 1)

    def test_empirical_votes_and_radius_zero(self):
        rng = random.Random(1987)
        for n, m in itertools.product(range(1, 9), (1, 4, 16)):
            history = [[rng.randrange(2) for _ in range(n)] for _ in range(m)]
            scores = [sum(sum(bits[i:]) == 1 for bits in history) for i in range(n)]
            learned = fit(history, 0)
            self.assertEqual(learned["pooled"], learned["position"])
            self.assertEqual(learned["empirical"], scores.index(max(scores)))

    def test_empty_training_wins_tie(self):
        self.assertTrue(all(t == 0 for t in fit([[0, 0, 0]], 1).values()))

    def test_no_success_loses(self):
        spec = json.loads((Path(__file__).parent / "samples/shift.json").read_text())
        spec["observed"] = [0]*6
        result = demo(spec)
        for policy in result["policies"].values():
            self.assertFalse(policy["won"])
            self.assertIsNone(policy["selected"])

    def test_misaligned_mixture(self):
        example = mixture_example()
        self.assertEqual(example["mixture_optimal_win"], 1)
        self.assertEqual(example["marginal_threshold_actual_win"], 2/3)
        self.assertEqual((example["mixture_optimal_threshold"], example["marginal_threshold"]), (1, 2))

    def test_demo_invalid_input(self):
        for spec in (dict(probabilities=[float("nan")], history=[[1]], observed=[1]),
                     dict(probabilities=[0.5], history=[[2]], observed=[1]),
                     dict(probabilities=[0.5], history=[], observed=[1])):
            with self.assertRaises(ValueError):
                demo(spec)


if __name__ == "__main__":
    unittest.main()
