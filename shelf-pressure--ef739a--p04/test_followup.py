import unittest

from experiment import subset_dp
from shelf import solve
from supplementary import intervals, summarize_intervals


class FollowupTests(unittest.TestCase):
    def test_uncertainty_is_not_a_hit(self):
        limited = solve(10, [6, 5, 3, 2, 2, 2], 0)
        stats = summarize_intervals([limited])
        self.assertEqual(stats["ffd"]["hits"], [0, 1])
        self.assertEqual(stats["ffd"]["mean_excess"], [0, 1])
        self.assertEqual(intervals(limited)["ffd_theorem"], "implied_by_interval")
        wide = solve(100, [34] * 30, 0)
        self.assertEqual(intervals(wide)["ffd_theorem"], "inconclusive")

    def test_exact_and_definite_miss(self):
        row = solve(10, [6, 5, 3, 2, 2, 2])
        stats = summarize_intervals([row])
        self.assertEqual(stats["ffd"]["hits"], [0, 0])
        self.assertEqual(stats["ffd"]["mean_excess"], [1, 1])
        self.assertEqual(intervals(row)["ffd_theorem"], "verified_at_optimum")

    def test_pruning_and_ablation(self):
        items = [24, 23, 13, 20, 21, 19, 24, 24, 12, 15, 18, 27]
        ref, fast = (solve(60, items, pruning=s) for s in ("classic", "residual"))
        expected = subset_dp(60, items)
        self.assertEqual(ref["upper"], expected)
        self.assertEqual((fast["lower"], fast["upper"]), (expected, expected))
        self.assertEqual(ref["witness"], fast["witness"])
        self.assertLess(fast["nodes"], ref["nodes"])

    def test_large_capacity_fallback(self):
        result = solve(10**90, [10**89]*10)
        self.assertFalse(result["subset_enabled"])
        self.assertEqual(result["upper"], 1)
