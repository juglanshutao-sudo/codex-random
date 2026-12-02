import math
import unittest

import numpy as np
from scipy.interpolate import PPoly

import study


class Metrics(unittest.TestCase):
    def test_natural_plateau_closed_form(self):
        x = np.arange(4.0)
        y = np.array([0., 0., 1., 1.])
        for name, curve in study.fits(x, y).items():
            m = study.geometry(curve, x, y)
            expected = 2 / (9 * math.sqrt(3)) if name == "natural" else 0
            self.assertAlmostEqual(m["escape"], expected, places=14)
            self.assertAlmostEqual(m["drawdown"], expected, places=14)

    def test_internal_reversal_without_escape(self):
        # Derivative vanishes at 0.3 and 0.7, both turning points are inside [0,1].
        p = PPoly(np.array([[1/3], [-0.5], [0.21], [0.]]), [0., 1.])
        x = np.array([0., 1.])
        m = study.geometry(p, x, p(x))
        self.assertAlmostEqual(m["escape"], 0.)
        self.assertAlmostEqual(m["drawdown"], float(p(.3) - p(.7)), places=14)
        self.assertAlmostEqual(m["peak_x"], .3)
        self.assertAlmostEqual(m["trough_x"], .7)

    def test_two_point_constant_and_affine(self):
        for y in ([.5, .5], [0., 1.]):
            x = np.array([0., 1.])
            for p in study.fits(x, np.array(y)).values():
                m = study.geometry(p, x, y)
                self.assertLess(m["escape"], 1e-14)
                self.assertLess(m["drawdown"], 1e-14)

    def test_uniform_control_can_independently_refute_extended_comparison(self):
        rows = list(study.registered_rows())
        for row in rows:
            if (row["truth"], row["n"], row["jitter"], row["method"]) == ("smooth", 6, 0., "natural"):
                row["rms"] = 1.
        verdict, _ = study.summarize(rows)
        self.assertTrue(verdict["H2_supported_in_design"])
        self.assertFalse(verdict["H2_including_uniform_controls"])
        self.assertEqual(len(verdict["H2_uniform_controls"]), 3)

    def test_physical_domain_integration(self):
        x = np.array([0., .001, 1.])
        p = study.fits(x, np.zeros(3))["linear"]
        self.assertAlmostEqual(study.rms(p, lambda t: t**2, x), 1/math.sqrt(5), places=13)


if __name__ == "__main__":
    unittest.main()
