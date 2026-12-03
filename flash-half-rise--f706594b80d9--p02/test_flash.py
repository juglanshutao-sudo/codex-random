import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.integrate import quad

from flash import record, summary
from inverse import box, estimates, half_crossing, impulse, normalize
from joint import fit_clock
from slab import finite_volume


class FlashTests(unittest.TestCase):
    def test_box_matches_independent_quadrature(self):
        for t in (.0001, .03, .0599999, .0600001, .12, 2):
            for width in (.0000000001, .014, .12, 1):
                # Integrate over fractional pulse duration to retain precision
                # for very short widths without subtracting close endpoints.
                oracle = quad(lambda z: impulse(np.array([t-width*z]))[0], 0, 1,
                              epsabs=1e-12)[0]
                self.assertAlmostEqual(box(np.array([t]), width)[0], oracle, delta=3e-9)

    def test_short_pulse_energy_and_causality(self):
        t = np.array([-.01, 0, 1e-7, 2e-7, .01, .15, 1.0])
        y, energy, expected = finite_volume(t, 2e-7)
        np.testing.assert_allclose(energy, expected, atol=1e-9)
        self.assertEqual(y[0], 0)
        self.assertAlmostEqual(y[-1], 1, delta=.001)
        self.assertAlmostEqual(energy[2], .5)

    def test_nonpositive_corrected_half_time(self):
        t = np.arange(-.3, 1.5, .05)
        y = np.clip(10*t, 0, 1)
        result = estimates(t, y, 1, 1)
        self.assertTrue(np.isnan(result["centroid"]))
        self.assertGreater(result["onset"], 0)

    def test_review_early_half_rise_and_recrossing(self):
        t, _, y = record(1, 10, 0, .001388, -.01388, .055, 9)
        norm = normalize(t, y)
        self.assertAlmostEqual(half_crossing(t, norm), -.0015514338429121093)
        self.assertGreater(half_crossing(t[t >= 0], norm[t >= 0]), 0)
        result = summary(t, y, 1, 10, 0)
        for method in ("onset", "centroid"):
            self.assertIsNone(result[method]["alpha_mm2_s"])
            self.assertEqual(result[method]["reason"], "nonpositive_first_half_time")

    def test_review_sample_cap(self):
        ideal = .1388/10
        dt = ideal/1600
        t, _, _ = record(1, 10, 798.5*dt, dt, 0, 0, 0)
        self.assertEqual(len(t), 20000)
        for width, step in [(799.5*dt, dt), (0, 8.328208205205129e-06)]:
            with self.assertRaisesRegex(ValueError, "20000"):
                record(1, 10, width, step, 0, 0, 0)

    def test_unusable_record(self):
        with self.assertRaises(ValueError):
            normalize(np.arange(20), np.ones(20))
        with self.assertRaises(ValueError):
            normalize(np.arange(-10, 10), np.ones(20))
        self.assertTrue(np.isnan(half_crossing(np.arange(5), np.zeros(5))))

    def test_seed_and_diffusive_scaling(self):
        t, clean, noise = record(1, 10, .001, .001, -.0001, .001, 7)
        tt, cc, yy = record(2, 40, .001, .001, -.0001, .001, 7)
        np.testing.assert_array_equal(t, tt)
        np.testing.assert_array_equal(clean, cc)
        np.testing.assert_array_equal(noise, yy)

    def test_joint_unknown_clock(self):
        for offset in (-.006, .006):
            t, _, y = record(1, 10, .007, .0005, offset, .002, 7)
            fixed = estimates(t, y, 1, .007)["box_fit"]
            result = fit_clock(t, y, 1, .007, fixed)
            self.assertEqual(result["status"], "resolved")
            self.assertAlmostEqual(result["alpha_mm2_s"], 10, delta=.1)
            self.assertAlmostEqual(result["offset_s"], offset, delta=.0001)

    def test_joint_information_diagnostic(self):
        ideal = .1388/10
        t, _, y = record(1, 10, 12*ideal, ideal, .6*ideal, .04, 0)
        fixed = estimates(t, y, 1, 12*ideal)["box_fit"]
        result = fit_clock(t, y, 1, 12*ideal, fixed)
        self.assertIn(result["status"], ("weak", "unresolved"))
        self.assertTrue(result["reason"])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, "flash.py", "--out", tmp], check=True, capture_output=True)
            result = json.loads((Path(tmp)/"estimates.json").read_text())
            self.assertAlmostEqual(result["estimates"]["box_fit"]["alpha_mm2_s"], 10, delta=.05)
            with (Path(tmp)/"curve.csv").open() as f:
                self.assertGreater(len(list(csv.DictReader(f))), 50)
        err = subprocess.run([sys.executable, "flash.py", "--alpha", "-1"], capture_output=True)
        self.assertEqual(err.returncode, 2)


if __name__ == "__main__":
    unittest.main()

