from fractions import Fraction as F
from itertools import product
import unittest

from capacity import capacity_interval


class CapacityTests(unittest.TestCase):
    def test_interior_singleton_empty_and_concentrated(self):
        counts = [1, 3, 0]
        self.assertEqual(capacity_interval(counts, 0, F(7, 4)), (F(5, 12), F(7, 12)))
        self.assertEqual(capacity_interval(counts, 0, F(3, 2)), (F(1, 2), F(1, 2)))
        self.assertIsNone(capacity_interval(counts, 0, F(1)))
        self.assertIsNone(capacity_interval([0, 4, 0], 1, F(2)))
        self.assertEqual(capacity_interval([0, 4, 0], 1, F(3)), (F(1, 4), F(1)))
        self.assertEqual(capacity_interval([2], 0, F(1)), (F(1, 2), F(1)))

    def test_grid_and_endpoints_against_integer_load_oracle(self):
        # Every distinct labeled occupancy vector from 5 objects on 3 nodes.
        for cold in product(range(5), repeat=3):
            if sum(cold) != 4:
                continue
            for owner in range(3):
                counts = list(cold)
                counts[owner] += 1
                for cap in [F(4, 5), F(1), F(6, 5), F(3, 2), F(2), F(3), F(4)]:
                    interval = capacity_interval(counts, owner, cap)
                    probes = {F(i, 40) for i in range(8, 41)}
                    if interval:
                        for endpoint in interval:
                            probes.update(p for p in [endpoint, endpoint-F(1,999), endpoint+F(1,999)]
                                          if F(1,5) <= p <= 1)
                    for p in probes:
                        units = [count*(p.denominator-p.numerator) for count in cold]
                        units[owner] += 4*p.numerator
                        feasible = 3*max(units)*cap.denominator <= sum(units)*cap.numerator
                        predicted = interval is not None and interval[0] <= p <= interval[1]
                        self.assertEqual(feasible, predicted, (counts, owner, cap, p))

    def test_interior_example_survives_cli_workflow(self):
        import json
        from pathlib import Path
        from experiment import replay
        cfg = json.loads((Path(__file__).resolve().parents[1] / "configs/interior.json").read_text())
        rows, nodes = replay(cfg)
        base = next(r for r in rows if r["method"] == "hrw" and r["event"] == "base")
        members = [n for n in nodes if n["method"] == "hrw" and n["event"] == "base"]
        self.assertEqual([n["keys"] for n in members], [0, 1, 3])
        self.assertEqual((base["hot_share_min"], base["hot_share_max"]), ("5/12", "7/12"))
        for row in rows:
            p = F(row["hot_share"])
            inside = bool(row["capacity_feasible"]) and F(row["hot_share_min"]) <= p <= F(row["hot_share_max"])
            self.assertEqual(inside, row["nodes"] * row["peak_units"] <= F(row["headroom"]) * row["total_units"])
