import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from scipy import sparse
from experiment import ARMS, build_system, direct_control, paired_analysis, solve, stencil_product


class ResidualTests(unittest.TestCase):
    def test_stencil_agrees_with_sparse_and_direct_solution(self):
        d, b, a = build_system(9, 3, 12)
        x = np.random.default_rng(489).normal(size=b.size)
        np.testing.assert_allclose(stencil_product(d, x), a @ x, atol=1e-12)
        control = direct_control()
        self.assertEqual(control["symmetry_error"], 0)
        self.assertGreater(control["lambda_min"], 0)
        self.assertLess(control["relative_solution_error"], 1e-10)

    def test_seed_and_matrix_exactness(self):
        d, b, a = build_system(8, 3, 17)
        other_d, other_b, other_a = build_system(8, 3, 17)
        for first, second in [(d, other_d), (b, other_b), (a.data, other_a.data),
                              (a.data, a.data.astype(np.float32).astype(np.float64))]:
            np.testing.assert_array_equal(first, second)
        self.assertFalse(np.array_equal(b, build_system(8, 3, 18)[1]))

    def test_zero_rhs(self):
        d, b, a = build_system(3, 1, 12)
        for arm in ARMS:
            _, row = solve(a, d, b * 0, arm, 1e-5, 1)
            self.assertEqual((row["stop"], row["success"], row["products"]), ("zero_rhs", 1, 0))

    def test_one_eigendirection_and_exhaustion_before_refresh(self):
        # Constant vector on a 2x2 grid is an exact eigenvector.
        d, b, a = build_system(2, 0, 0)
        b.fill(1)
        for cap, reason, used in [(1, "budget_before_refresh", 1), (2, "recursive_target", 2)]:
            events = []
            x, row = solve(a, d, b, "late1", 1e-5, cap, lambda *v: events.append(v))
            self.assertEqual((row["stop"], row["products"], row["success"]), (reason, used, 1))
            self.assertEqual([e[0] for e in events], list(range(used + 1)))
            np.testing.assert_array_equal(x, b / 2)
        _, plain = solve(a, d, b, "plain32", 1e-5, 1)
        self.assertEqual(plain["products"], 1)

    def test_observer_and_budget(self):
        d, b, a = build_system(6, 2, 3)
        for arm in ARMS:
            for cap in [1, 17, 200]:
                events = []
                x, row = solve(a, d, b, arm, 1e-5, cap, lambda *v: events.append(v))
                other, quiet = solve(a, d, b, arm, 1e-5, cap)
                np.testing.assert_array_equal(x, other)
                self.assertEqual(row["true_rel"], quiet["true_rel"])
                self.assertLessEqual(row["products"], cap)
                self.assertLessEqual(row["refreshes"], 1)
                self.assertEqual(row["products"], len(events) - 1)
                self.assertEqual(row["true_rel"], events[-1][-1])

    def test_nonpositive_curvature(self):
        d, b, _ = build_system(2, 0, 1)
        _, row = solve(-sparse.eye(4, format="csr"), d, b, "plain32", 1e-5, 9)
        self.assertEqual((row["stop"], row["products"], row["success"]), ("breakdown", 1, 0))

    def test_published_evidence_shape_and_inference(self):
        with open("evidence/runs.csv") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 1024)
        for row in rows:
            for k in ["seed","grid","spread","success","false_success","products","refreshes"]:
                row[k] = int(row[k])
            row["true_rel"] = float(row["true_rel"])
            self.assertLessEqual(row["products"], 500)
            self.assertEqual(row["success"], float(row["true_rel"]) <= 1e-5)
        self.assertEqual(len({(r["grid"],r["spread"],r["seed"],r["arm"]) for r in rows}), 1024)
        with gzip.open("evidence/traces.csv.gz","rt") as f:
            trace = list(csv.DictReader(f))
        self.assertEqual(len(trace), sum(1+r["products"] for r in rows if r["seed"] == 0))
        inferred = paired_analysis(rows, 10000)
        report = json.loads(Path("evidence/report.json").read_text())
        for k in ["effect_pp", "ci95_pp", "verdict"]:
            self.assertEqual(inferred[k], report[k])

    def test_cli_validation_and_immutable_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "run"
            command = [sys.executable, "-B", "experiment.py", "--out", str(dest), "--grids","2",
                       "--spreads","0","--seeds","1","--bootstrap","30"]
            for args, status in [(["--cap","0"], 2), ([], 0), ([], 2)]:
                run = subprocess.run(command + args, capture_output=True)
                self.assertEqual(run.returncode, status, run.stderr)
            self.assertTrue((dest / "runs.csv").exists())


if __name__ == "__main__":
    unittest.main()
