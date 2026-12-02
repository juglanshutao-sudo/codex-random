"""Independent strain controls, analytic predictions, and equilibrium checks."""
import json
import unittest
from fractions import Fraction as Q
import subprocess
import sys

import numpy as np
from beam import ROOT, RULES, local_matrices, solve_case, sweep
from grade import SLENDERNESS, cases, rational_compliance

CONFIG = json.loads((ROOT / "inputs/sweep.json").read_text())


class Verification(unittest.TestCase):
    def test_rigid_motion_and_patch(self):
        for rule in ("full", "midpoint"):
            kb, ks = local_matrices(2., 3., 5., rule)
            for motion in ([1, 0, 1, 0], [0, 1, 2, 1]):
                np.testing.assert_allclose((kb + ks) @ motion, 0, atol=1e-13)
            shear = np.array([0, 0, 2, 0])
            self.assertAlmostEqual(shear @ ks @ shear, 10)
            curvature = np.array([0, 0, 2, 2])
            self.assertAlmostEqual(curvature @ kb @ curvature, 6)
            self.assertAlmostEqual(curvature @ ks @ curvature, 0 if rule == "midpoint" else 10/3)

    def test_registered_sweep(self):
        rows = sweep(CONFIG)
        self.assertEqual(len(rows), 72)
        self.assertLess(max(row["law_error"] for row in rows), 1e-7)
        equal_aspects = {}
        for row in rows:
            self.assertLess(row["relative_work_error"], 1e-7)
            self.assertLess(row["max_scaled_free_residual"], 1e-7)
            self.assertAlmostEqual(row["root_force"], -1, delta=1e-7)
            self.assertAlmostEqual(row["root_moment"], -1, delta=1e-7)
            if row["rule"] == "full":
                key = (row["slenderness"] / row["elements"])
                self.assertAlmostEqual(row["ratio"], equal_aspects.setdefault(key, row["ratio"]), delta=1e-7)

    def test_delft_condensed_tip(self):
        for aspect in (1, 10, 100, 1000):
            bending = 1 / (12 * aspect**3)
            shear = (5/6) / (2.6 * aspect)
            for rule in RULES:
                rigidity = bending + shear/12 if rule == "full" else bending
                expected = 1/shear + 1/(4*rigidity)
                measured = solve_case(CONFIG, aspect, 1, rule)["compliance"]
                self.assertLess(abs(measured/expected-1), 1e-7)

    def test_rational_uniform_oracle(self):
        for row in sweep(CONFIG):
            n, s = row["elements"], row["slenderness"]
            exact = rational_compliance([Q(1,n)]*n, Q(1,12*s**3),
                                        Q(5,6)/(2*(1+Q(3,10))*s), row["rule"])
            self.assertLess(abs(row["compliance"]/float(exact)-1), 1e-7)

    def test_custom_conditioning_guard(self):
        for aspect in ("1e6", "1e8"):
            run = subprocess.run([sys.executable, "-B", str(ROOT/"beam.py"),
                                  "--case", aspect, "32"], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn("numerically unreliable", run.stderr)
            self.assertEqual(run.stdout, "")

    def test_graded_reversal(self):
        rows = list(cases())
        self.assertLess(max(r["oracle_error"] for r in rows), 1e-7)
        ratios = {(r["aspect"], r["mesh"], r["rule"]):r["continuum_ratio"] for r in rows}
        for aspect in SLENDERNESS:
            self.assertLess(abs(ratios[aspect,"fine_tip","midpoint"] -
                                ratios[aspect,"fine_clamp","midpoint"]), 1e-7)
            self.assertGreater(ratios[aspect,"fine_clamp","full"], ratios[aspect,"fine_tip","full"])

    def test_boundaries(self):
        for s, n, rule in [(0, 1, "full"), (float("nan"), 1, "full"), (10, 0, "full"), (10, 1, "bad")]:
            with self.assertRaises(ValueError):
                solve_case(CONFIG, s, n, rule)
        signed = solve_case(dict(CONFIG, tip_force=-3), 10, 8, "midpoint")
        normal = solve_case(CONFIG, 10, 8, "midpoint")
        self.assertAlmostEqual(signed["ratio"], normal["ratio"])
        self.assertAlmostEqual(signed["root_force"], 3)


if __name__ == "__main__":
    unittest.main()
