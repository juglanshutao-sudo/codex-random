import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np

from stress import conditions, evaluate, linear_solutions
from transport import Case
from wind import write_table


class StressTests(unittest.TestCase):
    def test_linear_spectral_solutions_against_direct_local_stencils(self):
        initial = np.array([.8, .1, -.7, 1.2, .3, .41, .4])
        for courant in (-.7, .38):
            upwind, lw = initial.copy(), initial.copy()
            for _ in range(13):
                upstream = np.roll(upwind, int(np.sign(courant)))
                upwind += abs(courant) * (upstream - upwind)
                left, right = np.roll(lw, 1), np.roll(lw, -1)
                lw += .5 * (courant * (left - right) +
                            courant**2 * (right - 2 * lw + left))
            spectral_upwind, spectral_lw = linear_solutions(initial, courant, 13)
            np.testing.assert_allclose(spectral_lw, lw, atol=2e-15, rtol=0)
            np.testing.assert_allclose(spectral_upwind, upwind, atol=2e-15, rtol=0)

    def test_unit_cfl_cap_can_require_smaller_actual_steps(self):
        row, _ = evaluate("example", Case("hat", 31, 1.0, -1.3, .25, .413))
        self.assertLess(row["actual_cfl"], 1)
        self.assertAlmostEqual(row["steps"] * row["actual_cfl"], 1.3 * 31 * .413)
        self.assertLess(row["spectral_upwind_linf"], 1e-12)
        self.assertGreater(row["lw_final_excess"], 0.01)

    def test_exported_tie_has_missing_ratio(self):
        label, case = next((label, case) for label, case in conditions() if label == "zero_error_tie")
        row, _ = evaluate(label, case)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ties.csv"
            write_table(path, [row])
            with path.open(newline="") as stream:
                stored = next(csv.DictReader(stream))
            self.assertEqual((stored["ratio"], stored["win"]), ("", "False"))
