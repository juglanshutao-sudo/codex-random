import itertools
import random
import unittest
from fractions import Fraction
from itertools import accumulate

from unseen_mass import analytic, checks, draw, estimates, observe, rng_for, summary, trial, weights_for


class ExactValidation(unittest.TestCase):
    def test_oracle_with_duplicate_blocks_and_frozen_holdout(self):
        row = observe([3, 4, 1, 2], [0, 0, 2], 4, [1, 1, 2])
        self.assertEqual(row["unseen_weight"], 6)
        self.assertEqual(row["total_weight"], 10)
        self.assertEqual(row["holdout_novel"], 2)
        self.assertEqual(row["singleton_blocks"], 1)
        self.assertEqual(row["singleton_labels"], 0)

    def test_binomial_holdout_and_gt_by_exact_enumeration(self):
        weights = (1, 2, 5)
        p = [Fraction(x, 8) for x in weights]
        for b in (1, 3):
            mean_m, mean_gt, mean_hold, mean_mse = [Fraction(0)] * 4
            expected_mse = Fraction(0)
            for train in itertools.product(range(3), repeat=3):
                wt = p[train[0]] * p[train[1]] * p[train[2]]
                truth = sum(p[label] for label in set(range(3)) - set(train))
                mean_m += wt * truth
                expected_mse += wt * truth * (1-truth) / 2
                for hold in itertools.product(range(3), repeat=2):
                    w = wt * p[hold[0]] * p[hold[1]]
                    row = observe(weights, train, b, hold)
                    self.assertEqual(Fraction(row["unseen_weight"], row["total_weight"]), truth)
                    est = Fraction(row["holdout_novel"], 2)
                    mean_hold += w * est
                    mean_mse += w * (est - truth)**2
                    mean_gt += w * Fraction(row["singleton_labels"], 3*b)
            target, gt_bias = analytic(weights, 3)
            self.assertAlmostEqual(target, float(mean_m))
            if b == 1:
                self.assertAlmostEqual(gt_bias, float(mean_gt - mean_m))
            else:
                self.assertEqual(mean_gt, 0)
            self.assertEqual(mean_m, mean_hold)
            self.assertEqual(mean_mse, expected_mse)

    def test_uniform_closed_form(self):
        truth, bias = analytic(weights_for("uniform"), 128)
        self.assertAlmostEqual(truth, (255/256)**128)
        self.assertAlmostEqual(bias, (255/256)**127 / 256)

    def test_independent_streams_and_fixed_target(self):
        w = weights_for("zipf")
        cw = tuple(accumulate(w))
        args = (10, "zipf", 128, 4, 6)
        short = trial(*args, 2, w, cw)
        long = trial(*args, 19, w, cw)
        for field in ("seen", "unseen_weight", "singleton_blocks"):
            self.assertEqual(short[field], long[field])
        self.assertNotEqual(rng_for(*args, "train").random(), rng_for(*args, "holdout").random())

    def test_integer_sampler_boundary(self):
        class TicketDeck:
            def __init__(self):
                self.tickets = iter(range(7))

            def randrange(self, total):
                assert total == 7
                return next(self.tickets)
        self.assertEqual(draw([2, 3, 7], 7, TicketDeck()), [0, 0, 1, 2, 2, 2, 2])

    def test_zero_mass_and_all_singletons(self):
        row = dict(n=2, block=1, **observe([2, 3], [1, 0], 1, [0]))
        self.assertEqual(row["unseen_weight"], 0)
        self.assertEqual(estimates(row)["good_turing"], 1)
        self.assertEqual(estimates(row)["holdout"], 0)

    def test_reject_partial_blocks(self):
        with self.assertRaises(ValueError):
            trial(7, "uniform", 5, 2, 0, 10, [1, 2], [1, 3])

    def test_failed_hypothesis_reported(self):
        row = dict(n=2, block=1, family="example", **observe([1, 1], [0, 0], 1, [0]))
        results = list(checks([row, row], list(summary([row, row], [1, 1]))))
        self.assertTrue(all(not r["passed"] for r in results))


if __name__ == "__main__":
    unittest.main()
