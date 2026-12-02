import unittest
from fractions import Fraction as F
from itertools import permutations
from math import comb, perm

from sequence import joint_counts, monitor, stopping_replays


class SequentialTest(unittest.TestCase):
    def test_independent_prefix_enumeration(self):
        # Compute tails directly, without inverting the estimator's upper bound.
        for n, horizon, level in [(7, 4, F(3, 4)), (8, 5, F(4, 5)), (5, 5, F(2, 3))]:
            for method in ["equal_spend", "per_look"]:
                alpha = (1 - level) / (horizon if method == "equal_spend" else 1)
                for k, row in enumerate(joint_counts(n, horizon, level, method), 1):
                    joint = fixed = 0
                    for draw in permutations(range(1, n + 1), k):
                        fits = [F(comb(max(draw[:t]), t), comb(n, t)) > alpha
                                for t in range(1, k + 1)]
                        joint += all(fits)
                        fixed += fits[-1]
                    self.assertEqual((joint, fixed, perm(n, k)), (row["all_look_hits"],
                                     row["look_hits"], row["total_paths"]))
                    if method == "equal_spend":
                        self.assertGreaterEqual(F(joint, perm(n, k)), level)

    def test_stopping_policy_uses_only_first_card(self):
        rows = stopping_replays()
        for method, expected in [("per_look", [304, 308, 264, 264]),
                                 ("equal_spend", [342, 350, 332, 322])]:
            paths = [r for r in rows if r["method"] == method]
            self.assertEqual(sum(r["look_stopped"] == 1 for r in paths), 4 * 19)
            totals = [sum(r[col] for r in paths) for col in
                      ("hit_first", "hit_second", "hit_stopped", "hit_both")]
            self.assertEqual(totals, expected)

    def test_stream_order_matters_and_horizon_is_fixed(self):
        a = monitor([2, 17], 2, F(4, 5))
        b = monitor([17, 2], 2, F(4, 5))
        self.assertEqual(a["alpha_per_look"], "1/10")
        self.assertEqual(a["trajectory"][0]["simultaneous_upper"], 19)
        self.assertEqual(a["trajectory"][1]["simultaneous_upper"], 52)
        self.assertNotEqual(a["trajectory"][0], b["trajectory"][0])
        for sample, horizon in (([6, 3], 1), ([1], 0), ([4, 4], 2), ([], 4)):
            with self.assertRaises(ValueError):
                monitor(sample, horizon, F(4, 5))
