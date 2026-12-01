"""Independent strain controls, analytic predictions, and equilibrium checks."""
import json
import unittest
from pathlib import Path

import numpy as np
from beam import ROOT, local_matrices, solve_case, sweep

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
