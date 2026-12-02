"""Independent hand calculations for interval support and CDF boundary behavior."""
import json
import math
from pathlib import Path
import subprocess
import sys
import random
import unittest

from interval_mass import fit, cdf, sorted_midpoints


class TurnbullTests(unittest.TestCase):
    def test_disjoint(self):
        rows = [(0, 2)] * 3 + [(2, 4)]
        m = fit(rows)
        self.assertEqual(m["cells"], [(0, 2), (2, 4)])
        self.assertAlmostEqual(m["mass"][0], .75, places=7)
        self.assertAlmostEqual(m["loglik"], 3 * math.log(.75) + math.log(.25))
        self.assertEqual(cdf(m, 0), (0, 0, 0))
        self.assertAlmostEqual(cdf(m, 1)[0], 0)
        self.assertAlmostEqual(cdf(m, 1)[2], .75)
        self.assertAlmostEqual(cdf(m, 2)[0], .75)
        self.assertAlmostEqual(cdf(m, 2)[2], .75)

    def test_overlap(self):
        rows = [(0, 2)] * 2 + [(1, 3), (2, 4)]
        m = fit(rows, tol=1e-10)
        self.assertEqual(m["cells"], [(1, 2), (2, 3)])
        self.assertAlmostEqual(m["mass"][0], 2 / 3, places=8)
        oracle = max(2 * math.log(k/1000) + math.log(1-k/1000) for k in range(1, 1000))
        self.assertLess(abs(oracle - m["loglik"]), 1e-5)


    def test_support_against_all_endpoint_subsets(self):
        rng = random.Random(29)
        for _ in range(40):
            rows = [tuple(sorted(rng.sample(range(9), 2))) for _ in range(10)]
            edges = sorted({x for row in rows for x in row})
            signatures = {(a, b): {i for i, (l, r) in enumerate(rows) if l < b <= r}
                          for a, b in zip(edges, edges[1:])}
            expected = [cell for cell, signature in signatures.items()
                        if signature and not any(signature < s for s in signatures.values())]
            model = fit(rows, tol=1e-6)
            self.assertEqual(model["cells"], expected)
            self.assertAlmostEqual(sum(model["mass"]), 1)
            self.assertTrue(all(p >= 0 for p in model["mass"]))
            self.assertTrue(model["converged"])

    def test_invariance_and_bounds(self):
        rows = [(0, 2), (0, 2), (1, 3), (2, 4)]
        ref = fit(rows)
        moved = fit([(3*l+9, 3*r+9) for l, r in reversed(rows * 2)])
        for k in range(41):
            q = k/10
            lower, rep, upper = cdf(ref, q)
            self.assertLessEqual(lower, rep)
            self.assertLessEqual(rep, upper)
            for a, b in zip((lower, rep, upper), cdf(moved, 3*q+9)):
                self.assertAlmostEqual(a, b)
        self.assertFalse(fit(rows, tol=1e-12, max_iter=1)["converged"])

    def test_adjacent_float_cli(self):
        path = Path(__file__).resolve().parent
        result = subprocess.run([sys.executable, "-B", str(path/"interval_mass.py"),
                                 str(path/"data"/"adjacent.csv"), "--times", "1",
                                 "1.0000000000000002"], capture_output=True, check=True)
        points = json.loads(result.stdout)["cdf"]
        for point, expected in zip(points, [0.0, 1.0]):
            for field in ("lower", "uniform", "upper", "midpoint_ecdf"):
                self.assertEqual(point[field], expected, (field, point["t"]))

    def test_midpoint_at_binary_extremes(self):
        from bisect import bisect_right
        for l in (0.0, 1.0, math.nextafter(sys.float_info.max, 0.0)):
            r = math.nextafter(l, math.inf)
            mid = sorted_midpoints([(l, r)])
            self.assertEqual(bisect_right(mid, l), 0)
            self.assertEqual(bisect_right(mid, r), 1)
        self.assertEqual(bisect_right(sorted_midpoints([(1., 3.)]), 2.), 1)

    def test_invalid_input(self):
        for rows in ([], [(1, 1)], [(-1, 0)], [(1, math.inf)], [(math.nan, 1)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                fit(rows)


if __name__ == "__main__":
    unittest.main(verbosity=2)
