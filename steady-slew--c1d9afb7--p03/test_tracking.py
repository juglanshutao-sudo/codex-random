import argparse
import unittest

from model import Case
from tracking import evaluate, tracking_seconds


class TrackingTime(unittest.TestCase):
    def test_cli_rejects_nonfinite_and_subperiod_values(self):
        for value in ("nan", "inf", "-inf", "0.5", "-5", "0", "invalid"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                tracking_seconds(value)
        self.assertEqual(tracking_seconds("1"), 1.0)
        self.assertEqual(tracking_seconds("1e5"), 100000.0)

    def test_ratio_time_cancels_error_term_during_saturation(self):
        from itertools import islice
        from model import KP, KI, LIMIT, simulate
        case = Case(.92, 175, 16, 420, 7)
        tt = KP / KI
        for sample in islice(simulate(case, "tracking", tt), case.hold):
            self.assertEqual(sample.limited_pct, LIMIT)
            predicted = LIMIT * (1 - (1 - 1 / tt) ** sample.time_s)
            self.assertAlmostEqual(sample.integral_pct, predicted, places=11)

    def test_changing_tracking_time_leaves_baselines_fixed(self):
        case = Case(.92, 175, 16, 420, None)
        original = evaluate(case, 45)
        slow = evaluate(case, 100000)
        self.assertEqual(slow["tracking_time_s"], 100000)
        for name in ("plain", "conditional"):
            self.assertEqual(original["controller_metrics"][name], slow["controller_metrics"][name])
        self.assertGreater(original["reduction_vs_plain"], .8)
        self.assertLess(slow["reduction_vs_plain"], .005)


class ExploratoryGrid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tracking import study_rows, strata
        cls.rows = list(study_rows())
        cls.groups = list(strata(cls.rows))

    def test_each_cell_has_all_nine_tracking_times_and_fixed_baselines(self):
        from collections import defaultdict
        from tracking import TRACKING_TIMES

        groups = defaultdict(list)
        for row in self.rows:
            groups[row["case_id"]].append(row)
        self.assertEqual(len(self.rows), 2016)
        self.assertEqual(len(groups), 224)
        for cells in groups.values():
            self.assertEqual([r["tracking_time_s"] for r in cells], list(TRACKING_TIMES))
            self.assertEqual(len({r["plain_iae_c_s"] for r in cells}), 1)
            self.assertEqual(len({r["conditional_iae_c_s"] for r in cells}), 1)

    def test_every_primary_cell_reappears_at_45_seconds(self):
        import csv
        from pathlib import Path
        path = Path(__file__).resolve().parent / "evidence/cells.csv"
        with path.open(newline="") as f:
            frozen = {r["case_id"]: float(r["gain_vs_plain"]) for r in csv.DictReader(f)
                      if r["strategy"] == "tracking"}
        projected = {r["case_id"]: r["reduction_vs_plain"] for r in self.rows
                     if r["tracking_time_s"] == 45 and r["hold_s"] in (5, 30, 420, 900)}
        self.assertEqual(len(frozen), 128)
        for case_id, result in frozen.items():
            self.assertAlmostEqual(projected[case_id], result, places=12)

    def test_slow_bound_and_stratum_denominators(self):
        from statistics import median

        self.assertEqual(len(self.groups), 252)
        self.assertEqual(sum(g["cells"] for g in self.groups), len(self.rows))
        self.assertTrue(all(g["cells"] == (4 if g["sensor"] == "clean" else 12)
                            for g in self.groups))
        slow = [r["reduction_vs_plain"] for r in self.rows
                if r["tracking_time_s"] == 100000 and r["hold_s"] in (420, 900)]
        self.assertEqual(len(slow), 64)
        self.assertEqual(median(slow), 0)
        self.assertLess(max(slow), .005)
        self.assertEqual(slow.count(0.0), 36)
