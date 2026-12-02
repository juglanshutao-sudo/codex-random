import json
import subprocess
import sys
import unittest

from raking import compare
from study import case, trial, witness


class RakingTests(unittest.TestCase):
    def test_independence_joint(self):
        result = compare([[2, 4], [3, 6]], [40, 60], [70, 30])
        self.assertLess(result["one_sweep"]["error"], 1e-12)
        self.assertLess(abs(result["ipf"]["table"][0][0]-28), 1e-12)

    def test_regular_and_cross_product(self):
        result = compare([[8, 2], [1, 9]], [40, 60], [70, 30])
        one, ipf = result["one_sweep"], result["ipf"]
        self.assertAlmostEqual(one["error"], 672/2945)
        self.assertLessEqual(ipf["error"], 1e-10)
        (a, b), (c, d) = ipf["table"]
        self.assertAlmostEqual(a*d/(b*c), 36)

    def test_hidden_cut_and_budget(self):
        impossible = compare([[1,0,0],[1,0,0],[1,1,1]], [3,3,4], [5,3,2])
        self.assertEqual(impossible["status"], "infeasible")
        self.assertEqual(impossible["cut"]["rows"], [0,1])
        self.assertAlmostEqual(impossible["cut"]["deficit"], 1)
        boundary = compare([[1,1],[0,1]], [5,5], [5,5], max_sweeps=2)
        self.assertEqual(boundary["ipf"]["status"], "budget_exhausted")
        self.assertEqual(boundary["ipf"]["table"][1][0], 0)

    def test_zero_targets(self):
        result = compare([[1,4,3],[2,1,2]], [0,10], [3,0,7])
        self.assertEqual(result["ipf"]["table"], [[0,0,0],[3,0,7]])

    def test_invalid_margins(self):
        for seed, rows, cols in [
                ([[1]], [1],[2]), ([[1]], [0],[0]), ([[1,-1]],[1],[1,0]),
                ([[float("nan")]], [1],[1]), ([[True]], [1],[1]), ([[1],[1,1]], [1,1],[2])]:
            with self.subTest(seed=seed,rows=rows), self.assertRaises(ValueError):
                compare(seed, rows, cols)

    def test_pairs_have_shared_truth(self):
        a, a0 = case(41001, "sparse", "separable")
        b, b0 = case(41001, "sparse", "interaction")
        self.assertEqual(a, b)
        self.assertNotEqual(a0, b0)
        result = trial(41001, "sparse", "separable")
        self.assertLess(result["ipf_tv"], 1e-8)

    def test_witness(self):
        w = witness()
        self.assertGreaterEqual(w["truths_tv"], .5)
        self.assertEqual(w["margins_a"], w["margins_b"])
        self.assertGreaterEqual(max(w["fit_tv_a"], w["fit_tv_b"]), .25)

    def test_cli_invalid_document(self):
        result = subprocess.run([sys.executable, "-B", "bench.py", "fit", "-"],
                                input="[]", capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
