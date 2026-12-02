import contextlib
import io
import json
import math
from pathlib import Path
import statistics
import tempfile
import unittest

from crossing import analyze, configuration, main, simulate


class ExperimentTests(unittest.TestCase):
    def test_budget_replay_and_contrast(self):
        config = configuration(4, 12, 28, 233)
        first = simulate(config)
        self.assertEqual(first, simulate(config))
        self.assertNotEqual(first["batches"], simulate(dict(config, seed=51))["batches"])
        results = analyze(first)
        self.assertEqual(results["work"]["grids_per_arm"], 336)
        self.assertFalse(results["protocol"]["registered_design"])
        for row in first["batches"]:
            self.assertEqual(sum(row["threshold_histogram"]), 28)
            self.assertTrue(all(c <= 4 for c in row["bfs_crossings"]))
        for arm in ("bfs", "permutation"):
            rows = results["batch_curves"][arm]
            differences = [r[4]-r[2] for r in rows]
            measured = results["statistics"][arm]["central_contrast"]
            self.assertAlmostEqual(measured["estimate"], statistics.mean(differences))
            self.assertAlmostEqual(measured["variance_per_batch"], statistics.variance(differences))
            self.assertAlmostEqual(measured["pooled_standard_error"],
                                   statistics.stdev(differences)/math.sqrt(len(rows)))
        for row in results["batch_curves"]["permutation"]:
            self.assertEqual(row, sorted(row))

    def test_exact_target_small_grid(self):
        # With one site the permuted threshold is deterministic and the entire
        # crossing curve is exactly p. No stochastic tolerance is necessary.
        result = analyze(simulate(configuration(1, 4, 7, 49)))
        for exact, mean in zip(result["probabilities"], result["statistics"]["permutation"]["mean"]):
            self.assertAlmostEqual(exact, mean)
        self.assertIsNone(result["protocol"]["central_ratio"])

    def test_constant_permutation_has_zero_variance_across_thirteen_batches(self):
        result = analyze(simulate(configuration(1, 13, 7, 42)))
        arm = result["statistics"]["permutation"]
        self.assertEqual(arm["pooled_standard_error"], [0.0] * 7)
        self.assertEqual(result["protocol"]["central_decision"], "undefined")
        self.assertIsNone(result["protocol"]["central_ratio"])

    def test_reject_impossibly_late_first_crossing(self):
        raw = simulate(configuration(2, 2, 7, 42))
        raw["batches"][0]["threshold_histogram"] = [0, 0, 0, 0, 7]
        with self.assertRaisesRegex(ValueError, "threshold histogram"):
            analyze(raw)

    def test_reject_malformed_data(self):
        raw = simulate(configuration(3, 2, 7, 23))
        raw["batches"][0]["threshold_histogram"][0] += 1
        with self.assertRaisesRegex(ValueError, "histogram"):
            analyze(raw)
        with self.assertRaises(ValueError):
            configuration(3, 4, 8, 75)

    def test_cli_pipeline_and_new_output(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.json"
            summary = Path(directory) / "summary.json"
            main(["run", "--side", "3", "--batches", "4", "--budget", "14", "--out", str(raw)])
            with contextlib.redirect_stdout(io.StringIO()):
                main(["analyze", str(raw), "--out", str(summary)])
            self.assertEqual(json.loads(summary.read_text())["work"]["grids_per_arm"], 56)
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["run", "--out", str(raw)])
