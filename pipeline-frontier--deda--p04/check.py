"""Model contract checks. Run with python check.py."""
import unittest
from fractions import Fraction
from math import ceil
from inventory import POLICIES, SCENARIOS, demand_path, simulate, targets
from study import mark_fronts
from recovery import first_clear_window, aggregate


class Contracts(unittest.TestCase):
    def test_independent_impulses(self):
        # Old backlog precedes new demand. With zero forecast, t0 depletes 16 units.
        # One-period transport orders generated t1 cannot reach the store before t2.
        rows = list(simulate([0]*24, [20, 8, 10, 0], "mean", 1, 2, 0))
        self.assertEqual((rows[0].immediate, rows[0].backlog), (16, 4))
        self.assertEqual((rows[1].retail_target, rows[1].retail_order, rows[1].transfer), (4, 8, 8))
        self.assertEqual((rows[2].retail_received, rows[2].old_fill, rows[2].immediate,
                          rows[2].backlog), (8, 8, 0, 14))
        self.assertEqual(rows[3].supply_received, rows[1].supply_order)

    def test_no_future_information(self):
        history, d = demand_path("flip", 71)
        for name in POLICIES:
            for t in (0, 1, 71, 72, 73, 119):
                original = list(simulate(history, d, name, 4, 5, 4))
                mutant = list(simulate(history, d[:t]+(100,) * (120-t), name, 4, 5, 4))
                self.assertEqual(original[:t], mutant[:t])
                for k in ("retail_target", "system_target", "supply_order", "retail_order", "transfer"):
                    self.assertEqual(getattr(original[t], k), getattr(mutant[t], k))

    def test_pipeline_and_service_balance(self):
        for scenario in SCENARIOS:
            h, d = demand_path(scenario, 14)
            for name in POLICIES:
                rows = list(simulate(h, d, name, 3, 4, 4))
                for t, r in enumerate(rows):
                    prev = rows[t-1] if t > 0 else None
                    self.assertEqual(r.demand, d[t])
                    self.assertEqual(r.retail_received, rows[t-3].transfer if t >= 3 else 0)
                    self.assertEqual(r.supply_received, rows[t-4].supply_order if t >= 4 else 0)
                    self.assertEqual(r.store, (prev.store if prev else 16)
                                     + r.retail_received - r.immediate - r.old_fill)
                    self.assertEqual(r.depot, (prev.depot if prev else 24) + r.supply_received - r.transfer)
                    self.assertEqual(r.old_fill, min(prev.backlog if prev else 0,
                                                     (prev.store if prev else 16) + r.retail_received))
                    self.assertFalse(r.store and r.backlog)
                    self.assertFalse(r.open_retail and r.depot)

    def test_matched_inputs_and_constant_equivalence(self):
        base = demand_path("season", 17)
        for regime in ("flip", "step"):
            h, d = demand_path(regime, 17)
            self.assertEqual(h, base[0])
            self.assertEqual(d[:72], base[1][:72])
        for lead in (1, 12, 17):
            paths = [list(simulate(*demand_path("constant", 0), policy, lead, 3, 4))
                     for policy in POLICIES]
            self.assertEqual(paths[0], paths[1])
            self.assertEqual(paths[0], paths[2])

    def test_exact_integer_targets(self):
        n = 2**53 + 1
        for policy in POLICIES:
            self.assertEqual(targets([n]*24, policy, 2, 3, 4), (3*n+4, 6*n+8))
        history = [n+5]*12 + [n-1]*10 + [n+1, n+3]
        correction = sum(history[-i]-history[-i-12] for i in (1, 2, 3)) * Fraction(1, 3)
        for policy in POLICIES:
            slots = ({"mean": [Fraction(sum(history[-12:]), 12)]*12,
                      "seasonal": history[-12:],
                      "corrected": [max(0, x+correction) for x in history[-12:]]})[policy]
            expected = tuple(ceil(sum(slots[t % 12] for t in range(h))) for h in (16, 30))
            self.assertEqual(targets(history, policy, 15, 14, 0), expected)

    def test_recovery_censoring(self):
        self.assertEqual(first_clear_window([0]*48), 12)
        self.assertEqual(first_clear_window([0]*11 + [1] + [0]*12), 24)
        self.assertEqual(first_clear_window([1]*36 + [0]*12), 48)
        self.assertIsNone(first_clear_window([1]*37 + [0]*11))
        records = [dict(event=True, observed_periods=12), dict(event=False, observed_periods=48)]
        self.assertEqual(aggregate(records)["median_confirmation"], 12)
        records.append(dict(event=False, observed_periods=48))
        self.assertIsNone(aggregate(records)["median_confirmation"])
        self.assertEqual(aggregate(records)["restricted_mean_wait_48"], 36)

    def test_boundary(self):
        self.assertEqual(targets(list(range(12))*2, "seasonal", 12, 1, 0), (66, 67))
        with self.assertRaises(ValueError):
            list(simulate([1]*24, [2], "mean", 0, 3, 1))
        with self.assertRaises(ValueError):
            list(simulate([1]*24, [-1], "mean", 1, 3, 1))

    def test_frontier_ties(self):
        points = [dict(fill=f, cost=c) for f, c in [(1, 2), (1, 2), (.8, 3), (.7, 1)]]
        mark_fronts(points)
        self.assertEqual([p["front"] for p in points], [1, 1, 0, 1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
