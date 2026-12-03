import csv
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import cadence as c

ROOT = Path(__file__).resolve().parent


class ScientificChecks(unittest.TestCase):
    def test_uniform_path_counter_against_exhaustive_small_paths(self):
        for remaining in range(8):
            for drift in range(-4, 5):
                count = 0
                for steps in itertools.product((-1, 1), repeat=remaining):
                    path = np.r_[drift, drift + np.cumsum(steps)]
                    count += bool(path[-1] == 0 and np.max(abs(path)) <= 4)
                self.assertEqual(c.completions(remaining, drift), count)
        for seed in range(90):
            t = c.schedule(random.Random(seed))
            self.assertEqual(t[-1], 240)
            self.assertLessEqual(max(abs(t-2.5*np.arange(97))), 2)
            self.assertEqual(np.count_nonzero(np.diff(t) == 3), 48)

    def test_fft_window_direct(self):
        t = c.schedule(random.Random(57))
        bins = c.WINDOW_BINS[::17]
        ref = abs(np.exp(-2j*np.pi*np.outer(bins/c.FFT, t)).mean(axis=1))**2
        np.testing.assert_allclose(c.window(t)[::17], ref, atol=1e-14)

    def test_fft_estimator_against_explicit_lstsq(self):
        rng = np.random.default_rng(112)
        t = c.schedule(random.Random(2340))
        bins = np.arange(58, 880, 7)
        keep = rng.random((6,97)) > .22
        values = rng.normal(size=(6,97)) + 11
        freq, power = c.detector(t, values, keep, bins)
        for i, m in enumerate(keep):
            y = values[i,m]
            gains = []
            for f in bins/c.FFT:
                p = 2*np.pi*f*t[m]
                x = np.column_stack([np.ones(len(y)), np.cos(p), np.sin(p)])
                residual = y - x @ np.linalg.lstsq(x, y, rcond=None)[0]
                gains.append(1 - residual @ residual / sum((y-y.mean())**2))
            best = np.argmax(gains)
            self.assertEqual(freq[i], bins[best]/c.FFT)
            self.assertAlmostEqual(power[i], gains[best], places=12)

    def test_noiseless_band_extremes_and_constant(self):
        t = c.schedule(random.Random(3))
        bins = np.arange(58,884)
        fs = bins[[0, -1]]/c.FFT
        values = 3 + np.cos(2*np.pi*np.outer(fs,t) + .9)
        mask = np.ones_like(values, dtype=bool)
        f, score = c.detector(t, values, mask, bins)
        np.testing.assert_allclose(f, fs)
        np.testing.assert_allclose(score, 1)
        with self.assertRaisesRegex(ValueError, "constant"):
            c.detector(t, np.ones_like(values), mask, bins)

    def test_invalid_gap_reports_first_violation(self):
        with self.assertRaisesRegex(ValueError, "index 5"):
            c.read_times([2]*48 + [3]*48)
        with self.assertRaisesRegex(ValueError, "integer"):
            c.read_times([2.0, 3]*48)

    def test_published_pairing_and_summary(self):
        summary = json.loads((ROOT/"demo/summary.json").read_text())
        cells = {}
        with (ROOT/"demo/recoveries.csv").open() as f:
            for r in csv.DictReader(f):
                key = (int(r["group"]), int(r["trial"]), r["scenario"])
                value = float(r["true_freq"])
                item = cells.setdefault(key, {"true": value})
                self.assertEqual(value, item["true"])
                self.assertNotIn(r["schedule"], item)
                hit = int(abs(float(r["peak_freq"])-value) <= 1/240)
                self.assertEqual(hit, int(r["recovered"]))
                item[r["schedule"]] = hit
        self.assertEqual(len(cells), c.GROUPS*c.TRIALS*2)
        with np.load(ROOT/"demo/paired_inputs.npz") as raw:
            for g in range(c.GROUPS):
                mask = raw[f"g{g}_skip_keep"]
                np.testing.assert_equal(mask.sum(axis=1), 78)
                self.assertTrue(mask[:, [0,-1]].all())
                for i, f0 in enumerate(raw[f"g{g}_true"]):
                    self.assertEqual(cells[g,i,"complete"]["true"], f0)
                    self.assertEqual(cells[g,i,"skip19"]["true"], f0)
        for scenario in c.SCENARIOS:
            rows = [v for k,v in cells.items() if k[2] == scenario]
            for base in c.DESIGNS[:2]:
                diff = np.array([r["selected"] - r[base] for r in rows])
                item = summary["paired_comparisons"][scenario][base]
                self.assertEqual(diff.mean(), item["difference"])
                self.assertEqual(int(sum(diff == 1)), item["selected_only"])
                self.assertEqual(int(sum(diff == -1)), item["baseline_only"])

    def test_cli_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            for args, message in [(["run","--out",temp], "already exists"),
                                  (["run","--out",temp,"--band","0.3","0.2"], "band"),
                                  (["run","--out",temp,"--tick-seconds","nan"], "tick-seconds"),
                                  (["inspect",temp+"/missing"], "No such file")]:
                proc = subprocess.run([sys.executable, "-B", str(ROOT/"cadence.py"), *args], capture_output=True, text=True)
                self.assertEqual(proc.returncode, 2)
                self.assertIn(message, proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
