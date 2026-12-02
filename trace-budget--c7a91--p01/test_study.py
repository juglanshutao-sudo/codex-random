import contextlib
import csv
import io
import json
import tempfile
import unittest
from unittest.mock import patch
from threadpoolctl import threadpool_limits
from pathlib import Path

import grid_report
import run
import trace_study as ts
import numpy as np


class NumericalTests(unittest.TestCase):
    def test_independent_dense_and_diagonal_controls(self):
        r = ts.controls()
        self.assertAlmostEqual(r["dense_h"], r["implicit_h"], places=11)
        self.assertAlmostEqual(r["dense_pp"], r["implicit_pp"], places=11)
        self.assertEqual(r["both_queries"], 24)
        for value in r["controls"].values():
            self.assertEqual(value["hutch_abs"], 0)

    def test_shared_probes_without_sketch_residual_alias(self):
        u, z, s, g = ts.inputs(48, 4, 18, 5, 7, "random")
        np.testing.assert_allclose(u.T @ u, np.eye(4), atol=1e-14)
        np.testing.assert_array_equal(z[:, :6], s)
        np.testing.assert_array_equal(z[:, 6:12], g)
        self.assertFalse(np.array_equal(s, g))
        self.assertFalse(np.array_equal(s, ts.inputs(48, 4, 18, 5, 8, "random")[2]))

    def test_bootstrap_keeps_method_pairs(self):
        h = np.arange(1., 13.).reshape(6, 2)
        errors = np.stack([h, 3*h], axis=-1)
        draws = run.ratio_intervals(errors, 75, 828, np.array([True, True]))
        np.testing.assert_allclose(draws, 3)

    def test_analytic_baseline_independently(self):
        # For d=2,r=1 all directions are angles on a circle. Squared errors
        # are degree-four trigonometric polynomials; sixteen angles integrate exactly.
        spike = 2.0
        errors = []
        for angle in np.arange(16) * (2*np.pi/16):
            u = np.array([np.cos(angle), np.sin(angle)])
            a = np.eye(2) + spike * np.outer(u, u)
            for first in (-1, 1):
                for second in (-1, 1):
                    z = np.array([first, second])
                    errors.append((z @ a @ z - 4) / 4)
        exact = np.sqrt(np.mean(np.square(errors)))
        self.assertAlmostEqual(ts.analytic_hutch_rrmse(2, 1, 1, spike, "random"), exact)
        self.assertEqual(ts.analytic_hutch_rrmse(256, 4, 48, 256, "diagonal"), 0)
        self.assertEqual(ts.analytic_hutch_rrmse(256, 4, 48, 0, "random"), 0)
        self.assertEqual(ts.analytic_hutch_rrmse(8, 8, 3, 2, "random"), 0)

    def test_registration_requires_pinned_runtime(self):
        args = run.parse(["--out", "unused-output"])
        one = {"numpy":"2.3.5", "blas_pools":[{"num_threads":1}]}
        self.assertTrue(run.registered(args, one))
        for runtime in (dict(one, numpy="2.3.6"), dict(one, blas_pools=[]),
                        dict(one, blas_pools=[{"num_threads":1}, {"num_threads":3}])):
            self.assertFalse(run.registered(args, runtime))
        with threadpool_limits(1, user_api="blas"), patch.object(np, "__version__", "2.3.6"):
            self.assertFalse(run.registered(args))

    def test_host_threadpool_is_limited_and_restored(self):
        with tempfile.TemporaryDirectory() as tmp, threadpool_limits(3, user_api="blas"):
            args = run.parse(["--out", str(Path(tmp)/"new"), "--dim", "4", "--rank","1",
                              "--budget","3","--trials","2","--bootstrap","8","--spikes","1"])
            host = run.runtime_environment()
            self.assertTrue(host["blas_pools"])
            self.assertTrue(all(p["num_threads"] == 3 for p in host["blas_pools"]))
            run.write_run(args, Path(tmp))
            inside = json.loads((Path(tmp)/"summary.json").read_text())["runtime"]
            self.assertTrue(all(p["num_threads"] == 1 for p in inside["blas_pools"]))
            self.assertEqual(host, run.runtime_environment())

    def test_grid_report_requires_planned_design_and_both_orderings(self):
        plan = json.loads((run.ROOT/"docs/grid-plan.json").read_text())
        results = json.loads((run.ROOT/"evidence/crossover-grid/summary.json").read_text())
        comparison = grid_report.compare(results, plan)
        self.assertEqual(comparison["closest_oppositely_ranked_sampled_pair"], [4,5.5])
        self.assertEqual(comparison["unresolved_on_grid"], [4.5,5])
        for row in results["results"]:
            row["ratio_grid95_ci"] = [.9, 1.1]
        self.assertIsNone(grid_report.compare(results, plan)["closest_oppositely_ranked_sampled_pair"])
        results["configuration"]["seed"] += 1
        with self.assertRaisesRegex(ValueError, "seed"):
            grid_report.compare(results, plan)

    def test_rejects_invalid_inputs(self):
        for flags in (["--budget","4"], ["--budget","900"], ["--rank","0"],
                      ["--spikes","nan"], ["--spikes","1","1"], ["--trials","1"]):
            with self.subTest(flags=flags), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                run.parse(["--out","unused-output",*flags])

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            args = run.parse(["--dim","24","--rank","2","--budget","9","--trials","12",
                              "--spikes","0","4","--bootstrap","30","--out",str(directory/"new")])
            run.write_run(args, directory)
            summary = json.loads((directory/"summary.json").read_text())
            self.assertEqual(summary["decision"], "descriptive only")
            self.assertIsNone(summary["results"][0]["ratio"])
            with (directory/"trials.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 24)
            self.assertTrue(all(r["hutch_queries"] == r["hutchpp_queries"] == "9" for r in rows))
            active = [r for r in rows if float(r["spike"]) == 4]
            rms = np.sqrt(np.mean([float(r["hutch_rel"])**2 for r in active]))
            self.assertAlmostEqual(rms, summary["results"][1]["hutch_rrmse"])
            self.assertEqual((directory/"crossover.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                run.parse(["--out",str(directory)])


if __name__ == "__main__":
    unittest.main()
