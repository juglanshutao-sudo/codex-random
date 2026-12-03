import csv
import gzip
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.special import pbdv

from optics import Acquisition, edge, fold_shift, inverse, observe, peak_triplet
from oracle import audit_peak


class ExperimentChecks(unittest.TestCase):
    def test_geometry_and_inverse(self):
        self.assertAlmostEqual(edge(4/3), 42.0296588657, places=9)
        ns = np.linspace(1.2, 1.41, 19)
        self.assertTrue(np.all(np.diff([edge(n) for n in ns]) < 0))
        for n in ns:
            self.assertAlmostEqual(inverse(edge(n)), n, places=11)

    def test_fold_with_special_function(self):
        # d/dz of the closed-form convolution is proportional to D_(1/2)(-z).
        self.assertLess(abs(pbdv(0.5, -fold_shift())[0]), 1e-10)

    def test_boundary_and_seed(self):
        for n, sigma, pixel in ((1.2, 0.025, 1.0), (1.41, 2.0, 0.01)):
            a = Acquisition(n, sigma, pixel, seed=17, phase=0.43)
            x, y = observe(a)
            self.assertAlmostEqual(y.sum()*pixel, 1, places=10)
            peak, _ = peak_triplet(x, y)
            self.assertLess(abs(peak-audit_peak(n,sigma,pixel,0.43)), 0.004)
            self.assertTrue(np.array_equal(y, observe(a)[1]))

    def test_review_coarse_phase(self):
        a = Acquisition(1.3333333333, 0.3, 1, seed=17, phase=0.66)
        peak, _ = peak_triplet(*observe(a))
        self.assertLess(abs(peak-audit_peak(a.n,a.sigma,a.pixel,a.phase)), 0.0002)

    def test_calibration_keeps_observations_fixed(self):
        from calibration import evaluate
        cases, summary = evaluate(Path(__file__).parent / "evidence/v1")
        self.assertEqual(len(cases), 96)
        for i in range(0, len(cases), 6):
            group = cases[i:i+6]
            self.assertEqual(len({r["observed_peak_deg"] for r in group}), 1)
            self.assertEqual(len({r["baseline_n"] for r in group}), 1)
            for r in group:
                self.assertAlmostEqual(r["assumed_sigma_deg"], r["scale_factor"] * r["generated_sigma_deg"])
        ratios = {r["scale_factor"]: r["median_error_ratio"] for r in summary}
        for factor, expected in ((0.9,0.099758), (1.0,0.007969), (1.1,0.099748)):
            self.assertAlmostEqual(ratios[factor], expected, places=5)
        self.assertGreater(ratios[2.2], 1)

    def test_frozen_spectra(self):
        base = Path(__file__).parent / "evidence/v1"
        with (base / "conditions.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(16, len(rows))
        for row in rows:
            n, sigma = float(row["n"]), float(row["sigma_deg"])
            with gzip.open(base / f"profiles/n{n:.2f}_sigma{sigma:.2f}.csv.gz") as stream:
                x, y = np.loadtxt(stream, delimiter=",", skiprows=1).T
            self.assertAlmostEqual(peak_triplet(x,y)[0], float(row["peak_deg"]), places=7)

    def test_cli_recovery(self):
        cli = [sys.executable, "-B", str(Path(__file__).with_name("bowedge.py")), "simulate"]
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "example"
            invalid = subprocess.run(cli + ["--out", str(dest), "--n", "nan"], capture_output=True)
            self.assertEqual(invalid.returncode, 2)
            self.assertFalse(dest.exists())
            ok = subprocess.run(cli + ["--out", str(dest)], capture_output=True, check=True)
            data = json.loads(ok.stdout)
            self.assertAlmostEqual(data["total_mass"], 1)
            existing = subprocess.run(cli + ["--out", str(dest)], capture_output=True)
            self.assertEqual(existing.returncode, 2)
            self.assertEqual(data, json.loads((dest / "inversion.json").read_text()))


if __name__ == "__main__":
    unittest.main()
