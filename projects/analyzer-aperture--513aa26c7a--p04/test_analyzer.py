import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from polarimetry import Design, axial_error, true_state

ROOT = Path(__file__).resolve().parent
STANDARD = [0, 45, 90, 135]


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT/"analyzer.py"), *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT)


class LinearInverse(unittest.TestCase):
    def test_exact_difference_baseline(self):
        data = json.loads((ROOT/"evidence/v0.json").read_text())
        result = Design.make(data["angles_deg"], 0).fit(data["intensities"])
        np.testing.assert_allclose(result["stokes"], data["recovered"], atol=1e-13)
        self.assertAlmostEqual(result["degree_linear"], 0.5)

    def test_period_and_weak_signal(self):
        self.assertEqual(axial_error(1, 179), 2)
        self.assertEqual(axial_error(179, 1), -2)
        design = Design.make(STANDARD, 0.3)
        for axis in (179, -1, 359):
            result = design.fit(design.matrix @ true_state(100, 0.5, axis))
            self.assertAlmostEqual(result["axis_deg"], 179)
        for sigma in (0, 1):
            result = Design.make(STANDARD, sigma).fit([50.0]*4)
            self.assertIsNone(result["axis_deg"])
            self.assertEqual(result["axis_status"], "low_signal")
            np.testing.assert_allclose(result["stokes"], [100,0,0], atol=1e-12)

    def test_half_open_axis_bin(self):
        design = Design.make([0, 60, 90, 150], 0)
        result = design.fit([70, 40, 30, 60])
        self.assertGreaterEqual(result["axis_deg"], 0)
        self.assertLess(result["axis_deg"], 180)
        self.assertAlmostEqual(axial_error(result["axis_deg"], 0), 0)
        near = design.fit(design.matrix @ true_state(100, 0.4, 179.99999))
        self.assertAlmostEqual(near["axis_deg"], 179.99999, places=8)

    def test_rank_and_covariance(self):
        self.assertEqual(Design.make([0,180,-180,360], 1).fit([1]*4)["rank"], 1)
        self.assertIsNone(Design.make([0,0,90,90], 1).fit([1]*4)["stokes"])
        narrow = Design.make([0,5,10,15], 1)
        self.assertEqual(narrow.describe()["design_status"], "ill_conditioned")
        np.testing.assert_allclose(narrow.covariance, np.linalg.inv(narrow.matrix.T @ narrow.matrix), rtol=1e-10)
        wide = Design.make(STANDARD, 2)
        np.testing.assert_allclose(wide.covariance, np.diag([4,8,8]), atol=1e-12)


class CommandLine(unittest.TestCase):
    def test_end_to_end_paired_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)/"study"
            run = cli("study", target, "--trials", 400, "--axes", 0, 75, 179)
            self.assertEqual(run.returncode, 0, run.stderr)
            report = json.loads((target/"report.json").read_text())
            with (target/"noise.csv").open() as source:
                rows = list(csv.DictReader(source))
            self.assertEqual(len(rows), 1200)
            for case_no, case in enumerate(report["cases"]):
                noise = np.array([[float(row[f"epsilon{i}"]) for i in range(1,5)]
                                  for row in rows if int(row["case"]) == case_no])
                losses = []
                for name, data in case["plans"].items():
                    readings = noise + data["noiseless_intensities"]
                    angles = np.deg2rad(report["designs"][name]["angles_deg"])
                    matrix = np.array([np.ones(4), np.cos(2*angles), np.sin(2*angles)]).T / 2
                    fits = np.linalg.lstsq(matrix, readings.T, rcond=None)[0].T
                    errors = fits[:,1:] - case["true_stokes"][1:]
                    losses.append((errors**2).mean(axis=1))
                    stats = data["statistics"]
                    self.assertAlmostEqual(losses[-1].mean(), stats["linear_mse"]["mean"])
                    self.assertLess(abs(losses[-1].mean() - stats["predicted_linear_mse"]),
                                    5*stats["linear_mse"]["mc_se"])
                    if case_no == 0:
                        fit = cli("fit", target/f"first_{name}.csv", "--sigma", 1)
                        self.assertEqual(fit.returncode, 0, fit.stderr)
                        self.assertEqual(json.loads(fit.stdout), data["first_trial"])
                paired = losses[1]-losses[0]
                self.assertAlmostEqual(paired.std(ddof=1)/np.sqrt(400), case["paired_B_minus_A"]["mc_se"])
            self.assertEqual(cli("study", target).returncode, 2)

    def test_null_direction_and_rank_deficiency(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)/"zero"
            run = cli("study", target, "--degree", 0, "--angles-b", 8, 8, 8, 8,
                      "--sigma", 0, "--axes", 179, "--trials", 8)
            self.assertEqual(run.returncode, 0, run.stderr)
            case = json.loads((target/"report.json").read_text())["cases"][0]
            self.assertIsNone(case["paired_B_minus_A"])
            self.assertIsNone(case["plans"]["B"]["statistics"])
            stats = case["plans"]["A"]["statistics"]
            self.assertEqual(stats["axis_resolved_count"], 0)
            self.assertIsNone(stats["axis_mae_resolved_deg"])
            self.assertLess(stats["linear_mse"]["mean"], 1e-25)

    def test_invalid_inputs_leave_no_output(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)/"bad"
            for opts in (("--sigma", -1), ("--axes", "nan"), ("--degree", 2), ("--trials", 1)):
                self.assertEqual(cli("study", target, *opts).returncode, 2)
                self.assertFalse(target.exists())
            target.write_text("angle_deg,intensity\n0,5\n90,3\n")
            self.assertEqual(cli("fit", target, "--sigma", 0).returncode, 2)


if __name__ == "__main__":
    unittest.main()
