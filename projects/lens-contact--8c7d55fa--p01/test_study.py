import csv
from fractions import Fraction as F
import math
import tempfile
import unittest
from pathlib import Path

import mpmath as mp

from lens import reference
from study import measure, preset, sensitivity


class ExperimentTests(unittest.TestCase):
    def test_asymptotic_coefficient(self):
        # Local parabolas give A ~ (4/3)*sqrt(2 R r/(R+r))*g^(3/2).
        with mp.workdps(100):
            g = F(1, 2**70)
            value = reference(1, F(1, 2), F(3, 2)-g)
            leading = 4*mp.sqrt(mp.mpf(2)/3)/3 * mp.mpf(2)**(-105)
            self.assertLess(abs(value/leading - 1), mp.mpf('1e-20'))

    def test_half_spacing_ties_even(self):
        R, r = F(1), F(1, 2)
        step = F(3, 2) - F(math.nextafter(1.5, 0))
        for gap, expected_steps in [(step/2, 0), (step*3/4, 1), (step*3/2, 2)]:
            row = measure(R, r, gap)
            actual = F(3, 2) - F(float.fromhex(row["distance_hex"]))
            self.assertEqual(actual, expected_steps*step)
            if not actual:
                self.assertEqual(row["series_rel"], "")
                self.assertEqual(float(row["input_rel_signed"]), -1.)

    def test_v1_counterexample_and_control(self):
        row = preset(F(1, 2), 44, 0)
        self.assertEqual(float(row["input_rel_signed"]), 0.)
        self.assertLess(float(row["series_rel"]), 1e-10)
        self.assertGreater(float(row["acos_rel"]), 1.)
        row = preset(F(1), 56, 0)
        self.assertEqual(row["acos_rel"], "")
        self.assertEqual(float(row["actual_area_over_R2"]), 0.)

    def test_secondary_sweep(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            counts = sensitivity(out)
            with (out/"sensitivity.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(counts["positive_ideal_collapsed"], 6)
            self.assertEqual(len(rows), 39)
            self.assertEqual(len({(r["ratio"], r["requested_gap_lower_ulps"]) for r in rows}), 39)
