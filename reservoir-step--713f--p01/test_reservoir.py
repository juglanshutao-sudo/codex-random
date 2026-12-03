import csv
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path

from reservoir import advance, event_vertices, peak_metrics, reference, route, summarize, volume

ROOT = Path(__file__).resolve().parent


class ReservoirStudy(unittest.TestCase):
    def test_exact_hand_solution(self):
        end, mean = advance("exact_grid", 0, 3, 2, 2)
        self.assertAlmostEqual(end, 3 * (1 - math.exp(-1)))
        self.assertAlmostEqual(mean, 3 * math.exp(-1))
        self.assertAlmostEqual(advance("exact_grid", 1, 0, 2, 2)[1], 1 - math.exp(-1))

    def test_zero_input_and_steady_state(self):
        for method in ("trapezoid", "exact_grid"):
            for hours in (.01, 2, 20):
                self.assertEqual(advance(method, 0, 0, hours, 1), (0, 0))
                for value in advance(method, 3, 3, hours, 1):
                    self.assertAlmostEqual(value, 3)

    def test_sign_threshold_and_mean_lag(self):
        for x in [F("1.99"), F(2), F("2.01"), F(4)]:
            data = route("pulse", x, F(1), [(F(0), x, F(1))], 8 * x)
            s = summarize(data)
            formula = 2 * x * (2 - x) / (2 + x) ** 2
            self.assertAlmostEqual(s["first_dry_end"], float(formula))
            self.assertGreater(s["first_dry_mean"], 0)
            self.assertEqual(s["trap_min_mean"] < 0, x > 2)
            self.assertLess(s["max_cum_residual_fraction"], 1e-12)

    def test_overlap_and_reference(self):
        rain = [(F(".25"), F(".75"), F(2)), (F(".5"), F("1"), F(4))]
        self.assertEqual(volume(rain, F(0), F(2)), 3)
        end, mean = reference(0, rain, F(0), F(2), 1)
        # Superpose the analytical rectangular pulses at t=2.
        expected = sum(float(i) * (-math.expm1(-float(b-a))) * math.exp(-(2-float(b)))
                       for a, b, i in rain)
        self.assertAlmostEqual(end, expected)
        self.assertAlmostEqual(mean, (3 - expected) / 2)

    def test_exact_ratio_identity_survives_float_alias(self):
        literals = ["1.99999999999999999", "2", "2.00000000000000001"]
        identities = []
        for literal in literals:
            x = F(literal)
            s = summarize(route("pulse", x, F(1), [(F(0), x, F(1))], 8 * x))
            identities.append(s["ratio"])
            self.assertEqual(F(s["ratio"]), x)
            exact = 2 * x * (2 - x) / (2 + x) ** 2
            self.assertTrue(math.isclose(s["first_dry_end"], float(exact), rel_tol=1e-14))
        self.assertEqual(len(set(identities)), 3)

    def test_off_grid_peak_and_zero_rain(self):
        for rate in (F(0), F(1)):
            rain = [(F(".1"), F(".2"), rate)]
            vertices = event_vertices(rain, F(4), F(1))
            result = peak_metrics(route("storm", F(4), F(1), rain, F(4)), vertices)
            expected = float(rate) * -math.expm1(-.1)
            self.assertAlmostEqual(result["event_peak_m3_h"], expected)
            self.assertEqual(result["event_peak_time_h"], .2 if rate else 0)
            self.assertAlmostEqual(result["sampled_peak_m3_h"], expected * math.exp(-3.8))
            if rate:
                self.assertAlmostEqual(result["peak_loss_fraction"], 1 - math.exp(-3.8))
            else:
                self.assertEqual(result["peak_loss_fraction"], "")

    def test_cli_regenerates_default_and_custom(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "new"
            cmd = [sys.executable, str(ROOT / "reservoir.py"), "--out", str(target)]
            subprocess.run(cmd, env=env, check=True, capture_output=True)
            for name in ("steps.csv", "summary.csv", "settings.json", "hydrograph.svg", "event_vertices.csv"):
                self.assertEqual((target / name).read_bytes(), (ROOT / "evidence/default" / name).read_bytes())
            ET.parse(target / "hydrograph.svg")
            subprocess.run(cmd + ["--rain", "0.15:0.25:5", "--until", "3", "--storage", "2",
                                  "--ratios", "1,2.1"], env=env, check=True, capture_output=True)
            self.assertTrue(json.loads((target / "settings.json").read_text())["acceptance_passed"])
            with (target / "summary.csv").open() as stream:
                for row in csv.DictReader(stream):
                    if row["case"] == "storm":
                        self.assertEqual(float(row["input_m3"]), .5)
            result = subprocess.run(cmd + ["--rain", "2:1:4"], env=env, capture_output=True)
            self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
