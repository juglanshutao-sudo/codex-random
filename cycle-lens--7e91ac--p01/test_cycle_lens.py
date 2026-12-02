"""Independent checks of queue mechanics, inference, and evidence round trip."""
import csv
import math
from pathlib import Path
import tempfile
import unittest

import study


class CycleTests(unittest.TestCase):
    def test_boundaries_include_first_zero_and_singleton(self):
        draws = iter([(3., 1.), (1., 2.), (1., 3.), (1., 2.)])
        cycles = study.cycles_from(lambda: next(draws), 2)
        self.assertEqual(cycles, [(3, 3., 5.), (1, 0., 0.)])

    def test_customer_weighted_ratio_and_two_standard_errors(self):
        v = study.estimate([(3, 3., 5.), (1, 0., 0.)], .75)
        self.assertEqual(v["estimate"], .75)
        self.assertAlmostEqual((v["reg_hi"] - .75) / study.Z, .375)
        self.assertAlmostEqual((v["iid_hi"] - .75) / study.Z, math.sqrt(11/48))
        self.assertLess(v["iid_lo"], 0)
        self.assertEqual(v["reg_hit"], 0)
        self.assertEqual(v["iid_hit"], 0)
        self.assertEqual(v["longest_share"], .75)

    def test_zero_width_paths_count_as_misses_for_positive_truth(self):
        v = study.estimate([(1, 0., 0.), (1, 0., 0.)], .3)
        self.assertEqual([v[key] for key in ["reg_hi","reg_lo","iid_hi","iid_lo"]], [0]*4)
        self.assertEqual(v["reg_hit"] + v["iid_hit"], 0)

    def test_wilson_reference_and_paired_difference(self):
        self.assertAlmostEqual(study.wilson(0, 10)[1], 0.27753279986289)
        self.assertEqual(study.wilson(10,10)[1], 1)
        lo, hi = study.mean_bounds([1, -1, 0, 0])
        self.assertAlmostEqual(-lo, hi)
        self.assertAlmostEqual(hi, study.Z * math.sqrt(1/6))

    def test_replicates_are_reproducible_and_independently_keyed(self):
        a = study.trial(62, .75, 32, 0)
        self.assertEqual(a, study.trial(62, .75, 32, 0))
        self.assertNotEqual(a["customers"], study.trial(62, .75, 32, 1)["customers"])

    def test_reproducible_artifacts_and_corruption_detection(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            folder = root / "results"
            other = root / "other"
            for dest in (folder, other):
                study.run(dest, [.3,.75], [4,8], 10, 7)
                study.audit(dest)
            for f in folder.iterdir():
                self.assertEqual(f.read_bytes(), (other / f.name).read_bytes())
            raw = folder / "trials.csv"
            with raw.open(newline="") as f:
                rows = list(csv.DictReader(f))
            rows[0]["reg_hit"] = str(1-int(rows[0]["reg_hit"]))
            with raw.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaises(ValueError):
                study.audit(folder)

    def test_invalid_inputs_fail_before_creating_output(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "out"
            for loads, budgets, reps in [([1.], [4], 10), ([.5], [1], 10),
                                         ([.5], [4], 1), ([.5,.5], [4], 10)]:
                with self.assertRaises(ValueError):
                    study.run(root, loads, budgets, reps, 1)
                self.assertFalse(root.exists())


if __name__ == "__main__":
    unittest.main()
