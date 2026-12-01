import csv
import json
import math
import pathlib
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

from drift import ABAB, ABBA, certificate, read_cycle
from exact_check import fit_signal

ROOT = pathlib.Path(__file__).resolve().parent


class DesignTests(unittest.TestCase):
    def test_registered_linear_curvature_and_noise(self):
        for signs, adjusted, t, linear, quadratic, variance in [
            (ABAB, False, [0,1,2,3], -0.5, -1.5, 0.25),
            (ABBA, False, [0,1,2,3], 0, 1, 0.25),
            (ABBA, False, [0,1,2,4], 0.25, 2.75, 0.25),
            (ABBA, True, [0,1,2,4], 0, 30/17, 35/136),
        ]:
            with self.subTest(signs=signs, adjusted=adjusted, t=t):
                result = certificate(t, signs, adjusted)
                for expected, actual in [(1, result.gain), (0, result.offset),
                                         (linear, result.linear), (quadratic, result.quadratic),
                                         (variance, result.noise_factor)]:
                    self.assertAlmostEqual(expected, actual, places=11)

    def test_independent_exact_regression(self):
        for times in [(0,1,2,3), (0,1,2,4), (0,1,9,11), (5,6,20,21)]:
            for signs in [ABBA, ABAB]:
                readings = [13, 11, -8, 16]
                expected = fit_signal(times, signs, readings)
                actual = certificate(times, signs, True).estimate(readings)
                self.assertAlmostEqual(actual, float(expected), places=11)

    def test_time_unit_and_origin(self):
        weights = certificate([0,1,2,4], ABBA, True).weights
        for times in [[1e12 + 60*x for x in [0,1,2,4]], [0,0.001,0.002,0.004]]:
            other = certificate(times, ABBA, True).weights
            for w, v in zip(weights, other):
                self.assertAlmostEqual(w, v, places=11)

    def test_irregular_balanced_time_centroids(self):
        result = certificate([0, 1, 4, 5], ABBA, False)
        self.assertEqual(0, result.linear)
        self.assertEqual(0.25, result.noise_factor)

    def test_invalid_inputs(self):
        for times in [[1,0,2,4], [0,0,2,3], [0,1,math.inf,4], [0,1,2]]:
            with self.assertRaises(ValueError):
                certificate(times, ABBA, True)
        with self.assertRaises(ValueError):
            certificate([0,1,2,3], (1,1,1,1), True)
        with self.assertRaises(ValueError):
            certificate([0,1,2,3], ABBA, True).estimate([0,1,math.nan,3])

    def test_csv_and_cli(self):
        path = ROOT / "examples" / "delayed-abba.csv"
        times, signs, readings = read_cycle(path)
        self.assertEqual(ABBA, signs)
        self.assertAlmostEqual(10, certificate(times, signs, True).estimate(readings))
        cmd = [sys.executable, str(ROOT / "drift.py"), "analyze", str(path)]
        out = json.loads(subprocess.check_output(cmd))
        self.assertAlmostEqual(10.25, out["equal"]["estimate_uv"])
        self.assertAlmostEqual(10, out["linear_corrected"]["estimate_uv"])

    def test_malformed_csv_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            src = pathlib.Path(d) / "bad.csv"
            src.write_text("time_s,sign,reading_uv\n0,1,4\n1,-1,3\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_cycle(src)


if __name__ == "__main__":
    unittest.main()
