"""Cross-check endpoints against raw readings and the two gas balance equations."""
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_helium_cup import ROOT, fixture
from helium_cup import reduce_run


def equation(row, direction, delta, signs):
    base, high, eq = [F(row[k]) + s * delta for k, s in zip(
        ("base", "high", "equilibrium"), signs, strict=True)]
    # a*(sample chamber - solid) + b*reference chamber = 0
    if direction == "sample":
        return high - eq, base - eq
    return base - eq, high - eq


def extreme_volumes(d, index, delta):
    """Enumerate 2^9 raw-reading vertices, solving two linear equations each time."""
    sign_triples = list(product((-1, 1), repeat=3))
    blank, standard, sample = [d["cycles"][k] for k in (0, 1, index)]
    cases = [[equation(row, d["fill_first"], delta, signs) for signs in sign_triples]
             for row in (blank, standard, sample)]
    volumes = []
    for (a, b), (c, e), (i, j) in product(*cases):
        rhs = c * F(d["standard_cm3"])
        det = a * e - b * c
        cell = -rhs * b / det
        reference = a * rhs / det
        volumes.append(cell + j / i * reference)
    return min(volumes), max(volumes)


class PressureBoundTests(unittest.TestCase):
    def test_exhaustive_raw_reading_vertices_both_directions(self):
        for direction, delta in product(("sample", "reference"), (0., .05, .5, 1.)):
            d = fixture("published")
            if direction == "sample":
                d["fill_first"] = "sample"
                for row in d["cycles"]:
                    row["equilibrium"] = row["high"] + row["base"] - row["equilibrium"]
            d["reading_error_bound"] = delta
            a = reduce_run(d)["pressure_assessment"]
            self.assertEqual(a["status"], "bounded")
            for index in (2, 3):
                expected = extreme_volumes(d, index, F(delta))
                cycle = a["cycles"][d["cycles"][index]["id"]]
                actual = cycle["displaced_cm3_range"]
                self.assertLessEqual(F(actual[0]), expected[0])
                self.assertGreaterEqual(F(actual[1]), expected[1])
                for value, target in zip(actual, expected, strict=True):
                    self.assertAlmostEqual(value, float(target), places=13)
            check = extreme_volumes(d, 2, F(delta))
            expected = check[0] <= F(d["check_cm3"]) <= check[1]
            self.assertEqual(a["check_comparison"] == "within_reading_bound", expected)

    def test_single_count_reopen_and_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            for delta, expected_rc in [(0, 0), (.5, 3), (1, 3)]:
                path = Path(tmp) / (str(delta) + ".json")
                cmd = [sys.executable, str(ROOT / "helium_cup.py"),
                       str(ROOT / "examples/one-count.json"), "--reading-error", str(delta),
                       "--summary", "-o", str(path)]
                p = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(p.returncode, expected_rc)
                self.assertIn("独立检验球", p.stderr)
                report = json.loads(path.read_text())
                self.assertAlmostEqual(report["sample"]["cycle_density_g_cm3"]["mean"], .03132614936)
                if expected_rc:
                    a = report["pressure_assessment"]
                    self.assertEqual(a["reason"], "calibration_gap_includes_zero")
                    self.assertLessEqual(a["calibration_gap_range"][0], 0)

    def test_indistinguishable_empty_sample_and_pressure_order(self):
        d = fixture("published")
        d["reading_error_bound"] = .5
        d["cycles"][-1].update(high=2274, equilibrium=876)
        a = reduce_run(d)["pressure_assessment"]
        self.assertEqual(a["reason"], "displacement_includes_zero")
        self.assertNotIn("density_g_cm3_range", a["cycles"]["rock-1"])
        d["reading_error_bound"] = 500
        self.assertEqual(reduce_run(d)["pressure_assessment"]["reason"], "pressure_order")

    def test_repeated_cycles_share_one_calibration(self):
        d = fixture("repeats")
        d["reading_error_bound"] = .01
        a = reduce_run(d)["pressure_assessment"]
        self.assertEqual(a["status"], "bounded")
        lo, hi = a["mean_sample_cm3_range"]
        self.assertLess(lo, 10)
        self.assertGreater(hi, 10)
        self.assertAlmostEqual(a["mass_over_mean_volume_g_cm3_range"][0], 20 / hi)
        self.assertAlmostEqual(a["mass_over_mean_volume_g_cm3_range"][1], 20 / lo)

    def test_undefined_and_invalid_bounds(self):
        d = fixture("published")
        self.assertEqual(reduce_run(d)["pressure_assessment"]["status"], "not_assessed")
        for value in (-1, None, False, "0.5"):
            d["reading_error_bound"] = value
            with self.assertRaises(ValueError):
                reduce_run(d)
