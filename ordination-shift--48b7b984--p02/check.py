"""Exercise CLI parsing, independent spectral/distance checks, witnesses and boundaries."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from experiment import dump_csv

ROOT = Path(__file__).resolve().parent


def run_csv(path, *args):
    return subprocess.run([sys.executable, str(ROOT / "ordination.py"), str(path), *args],
                          text=True, capture_output=True)


def output(name, *args):
    proc = run_csv(ROOT / "data" / name, *args)
    if proc.returncode:
        raise AssertionError(proc.stderr)
    return json.loads(proc.stdout)


class Check(unittest.TestCase):
    def test_cycle(self):
        r = output("cycle.csv")
        np.testing.assert_allclose(r["raw_spectrum"], [2, 2, 0, -1], atol=1e-12)
        np.testing.assert_allclose(r["lingoes_spectrum"], [3, 3, 0, 0], atol=1e-12)
        self.assertAlmostEqual(r["c"], 1)
        self.assertGreater(r["lingoes"]["map_stress_raw"], r["positive"]["map_stress_raw"])
        self.assertLess(r["lingoes"]["full_stress_target"], 1e-12)
        self.assertEqual(r["raw_neighbors"][0], ["B", "D"])
        self.assertEqual(r["lingoes"]["raw_neighbor_sets_preserved"], 4)

    def test_triangle(self):
        r = output("triangle.csv")
        self.assertEqual(r["c"], 0)
        self.assertLess(r["positive"]["map_stress_raw"], 1e-12)
        self.assertEqual(r["raw_neighbors"], r["target_neighbors"])

    def test_tied_projection(self):
        r = output("tetrahedron.csv")
        for method in ["positive", "lingoes"]:
            self.assertTrue(r[method]["split_eigenspace"])
            self.assertIsNone(r[method]["raw_neighbor_sets_preserved"])

    def test_witness_via_gram(self):
        r = output("witness.csv")
        raw = np.array(r["raw_distance"])
        n = len(raw)
        j = np.eye(n) - np.ones((n, n))/n
        b = -0.5 * j @ (raw**2) @ j
        target = np.array(r["target_distance"])
        np.testing.assert_allclose(-0.5*j@(target**2)@j, b + r["c"]*j, atol=1e-12)
        for method in ["positive", "lingoes"]:
            x = np.array(r[method]["coordinates"])
            for sign in [1, -1]:
                x[:, 0] *= sign
                gram = x @ x.T
                sq = gram.diagonal()[:, None] + gram.diagonal() - 2*gram
                fit = np.sqrt(np.maximum(0, sq))
                np.testing.assert_allclose(fit, r[method]["map_distance"], atol=1e-10)
            idx = np.triu_indices(n, 1)
            independent = np.sqrt(((raw[idx] - fit[idx])**2).sum() / (raw[idx]**2).sum())
            self.assertAlmostEqual(independent, r[method]["map_stress_raw"])
        self.assertEqual(r["raw_neighbors"][3], ["E"])
        self.assertEqual(r["positive"]["neighbors"][3], ["C"])
        self.assertEqual(r["lingoes"]["neighbors"][3], ["E"])

    def test_errors(self):
        for arg in [("-k", "4"), ("-k", "0"), ("--spectral-tol", "nan"), ("--neighbor-tol", "-.1")]:
            self.assertEqual(run_csv(ROOT / "data/cycle.csv", *arg).returncode, 2)
        texts = ["sample,A,A\nA,0,1\nA,1,0", "sample,A,B\nB,0,1\nA,1,0",
                 "sample,A,B\nA,0,1", "sample,A,B\nA,0,nan\nB,nan,0",
                 "sample,A,B\nA,0,-1\nB,-1,0", "sample,A,B\nA,0,1\nB,2,0",
                 "sample,A,B\nA,1,1\nB,1,0"]
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / "input.csv"
            for contents in texts:
                path.write_text(contents)
                proc = run_csv(path, "-k", "1")
                self.assertEqual(proc.returncode, 2)
                self.assertIn("ordination:", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)

    def test_zero_scale(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / "zero.csv"
            dump_csv(path, list("ABC"), np.zeros((3, 3)))
            r = json.loads(run_csv(path).stdout)
            self.assertIsNone(r["positive"]["map_stress_raw"])
            self.assertEqual(r["positive"]["used_axes"], 0)
            self.assertEqual(r["raw_neighbors"][0], ["B", "C"])

    def test_grid_invariants(self):
        with (ROOT / "data/grid.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 640)
        self.assertEqual(len({(r["seed"], r["ring_weight"], r["k"]) for r in rows}), 640)
        self.assertLess(max(float(r["lingoes_full_target"]) for r in rows), 1e-9)
        planar = [r for r in rows if r["k"] == "2" and r["split"] == "False"]
        deltas = [float(r["lingoes_raw"]) - float(r["positive_raw"]) for r in planar]
        self.assertTrue(min(deltas) < -1e-10 < 1e-10 < max(deltas))
        gain = [int(r["lingoes_preserved"]) - int(r["positive_preserved"]) for r in planar]
        self.assertTrue(min(gain) < 0 < max(gain))


if __name__ == "__main__":
    unittest.main(verbosity=2)
