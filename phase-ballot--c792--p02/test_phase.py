import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from spectral import estimate
from study import SPEC, frame_for

ROOT = Path(__file__).parent


class SpectralTests(unittest.TestCase):
    def test_calibration_and_numerical_floor(self):
        t = 2 * np.pi * np.arange(128) / 128
        for window, gain in [("rectangular", 1), ("hann", .5)]:
            result = estimate(.8 * np.cos(19 * t + 1.3), 4096, window)
            self.assertAlmostEqual(result.bin_amplitude, .8)
            self.assertAlmostEqual(result.coherent_gain, gain)
            self.assertAlmostEqual(result.quadratic_hz, 608)
            if window == "rectangular":
                self.assertEqual(result.fit_status, "neighbor_floor")

    def test_direct_dft_reference_for_odd_frames(self):
        count = 93
        t = np.arange(count)
        signal = np.cos(2 * np.pi * 15.33 * t / count + .4)
        window = .5 - .5 * np.cos(2 * np.pi * t / count)
        spectrum = np.array([abs(sum(window * signal * np.exp(-2j * np.pi * k * t / count)))
                             for k in range(1 + count // 2)])
        k = int(np.argmax(spectrum))
        coeff = np.polyfit([-1, 0, 1], np.log(spectrum[k - 1:k + 2]), 2)
        result = estimate(signal, 930)
        self.assertEqual(result.integer_bin, k)
        self.assertAlmostEqual(result.quadratic_bin, k - coeff[1] / (2 * coeff[0]))
        self.assertAlmostEqual(result.quadratic_hz, 10 * result.quadratic_bin)

    def test_endpoint_gain_even_and_odd(self):
        for n, k in [(64, 0), (64, 32), (65, 32)]:
            samples = .8 * np.cos(2 * np.pi * np.arange(n) * k / n)
            result = estimate(samples, 8000, "rectangular")
            self.assertEqual(result.integer_bin, k)
            self.assertEqual(result.fit_status, "edge")
            self.assertAlmostEqual(result.bin_amplitude, .8)
            self.assertEqual(result.quadratic_bin, k)

    def test_extreme_scales_preserve_frequency(self):
        tone = np.cos(2 * np.pi * 15.29 * np.arange(104) / 104)
        normal = estimate(tone, 8192)
        for scale in [1e-290, 1e290]:
            tiny_or_large = estimate(scale * tone, 8192)
            self.assertAlmostEqual(tiny_or_large.quadratic_bin, normal.quadratic_bin)
            self.assertAlmostEqual(tiny_or_large.bin_amplitude / scale, normal.bin_amplitude)

    def test_reject_invalid_frames(self):
        for samples, rate in [(np.zeros(100), 1), (np.ones(7), 2), (np.ones(8), 0),
                              (np.array([np.nan] * 8), 8), (np.ones((4, 4)), 2),
                              (np.ones(9) + 1j, 1), (np.eye(1, 8)[0], 1)]:
            with self.subTest(rate=rate, shape=np.shape(samples)), self.assertRaises(ValueError):
                estimate(samples, rate)


class WorkflowTests(unittest.TestCase):
    def invoke(self, *args, stdin=""):
        return subprocess.run([sys.executable, "-B", str(ROOT / "ballot.py"), *args],
                              input=stdin, text=True, capture_output=True, check=False)

    def test_frame_replay_raw_row(self):
        fixture = self.invoke("frame", "unresolved", "0", "0")
        self.assertEqual(fixture.returncode, 0, fixture.stderr)
        run = self.invoke("estimate", "-", "--rate", "8192", stdin=fixture.stdout)
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        with (ROOT / "evidence/registered/trials.csv").open() as stream:
            row = next(r for r in csv.DictReader(stream)
                       if r["condition"] == "unresolved" and r["window"] == "hann" and r["replicate"] == "0")
        self.assertAlmostEqual(result["quadratic_bin"], float(row["quadratic_bin"]), places=11)
        self.assertEqual(len(list(csv.DictReader(io.StringIO(fixture.stdout)))), SPEC["length"])

    def test_malformed_cli(self):
        for args, stdin in [(("estimate", "-", "--rate", "8192"), "sample\n1,2\n"),
                            (("frame", "moderate", "4", "0"), ""),
                            (("frame", "moderate", ".15", "-1"), "")]:
            run = self.invoke(*args, stdin=stdin)
            self.assertEqual(run.returncode, 2)
            self.assertNotIn("Traceback", run.stderr)

    def test_full_study_and_reproducibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new"
            run = self.invoke("study", str(out))
            self.assertEqual(run.returncode, 0, run.stderr)
            result = json.loads(run.stdout)
            self.assertEqual(result["paired_rows"], 1920)
            self.assertTrue(result["registered_seed"])
            with (out / "trials.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 1920)
            keys = {(r["condition"], r["offset_bins"], r["replicate"]) for r in rows}
            self.assertEqual(len(keys), 960)
            official = json.loads((ROOT / "evidence/registered/result.json").read_text())
            self.assertAlmostEqual(result["mae_ratio"], official["mae_ratio"], places=10)
            self.assertEqual(result["counterexample_count"], official["counterexample_count"])
            self.assertEqual(self.invoke("study", str(out)).returncode, 2)

    def test_sampling_streams(self):
        a = frame_for(1, 2, 0, 32)[1]
        np.testing.assert_equal(a, frame_for(1, 2, 0, 32)[1])
        self.assertFalse(np.array_equal(a, frame_for(1, 2, 1, 32)[1]))
        self.assertFalse(np.array_equal(a, frame_for(1, 2, 0, 33)[1]))


if __name__ == "__main__":
    unittest.main()
