import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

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
