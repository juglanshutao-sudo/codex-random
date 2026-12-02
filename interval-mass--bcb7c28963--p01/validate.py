"""Independent hand calculations for interval support and CDF boundary behavior."""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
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


class CsvInputTests(unittest.TestCase):
    def run_csv(self, contents, *args):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "observations.csv"
            path.write_bytes(contents.encode("utf-8"))
            cli = Path(__file__).with_name("interval_mass.py")
            return subprocess.run([sys.executable, "-B", str(cli), str(path), *args],
                                  capture_output=True)

    def test_reject_ambiguous_header(self):
        for header, reason in (("L,R,R", "duplicate R"), ("L,L,R", "duplicate L"),
                               ("L,R,", "column 3"), ("L, ,R", "column 2"),
                               ("id,R", "missing L"), ("L,id", "missing R")):
            with self.subTest(header=header):
                result = self.run_csv(header + "\n0,1,2\n")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertIn("header", result.stderr.decode())
                self.assertIn("line 1", result.stderr.decode())
                self.assertIn(reason, result.stderr.decode())

    def test_reject_unnamed_overflow(self):
        for extra in ("9", ""):
            with self.subTest(extra=extra):
                # Quoted metadata spans two physical lines, then a blank line.
                result = self.run_csv('L,R,note\n0,1,"a\nb"\n\n1,2,ok,' + extra + '\n')
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertIn("line 5", result.stderr.decode())
                self.assertIn("4 fields", result.stderr.decode())
                self.assertIn("3", result.stderr.decode())

    def test_report_bad_row(self):
        for row, reason in (("1", "R"), ("abc,2", "L"), ("1,", "R"),
                            ("1,inf", "0 <= L < R"), ("2,1", "0 <= L < R"),
                            ('0,"2', "CSV")):
            with self.subTest(row=row):
                result = self.run_csv("L,R\n0,1\n\n" + row + "\n")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertIn("line 4", result.stderr.decode())
                self.assertIn(reason, result.stderr.decode())
                self.assertNotIn("Traceback", result.stderr.decode())

    def test_named_metadata_preserves_published_output(self):
        data = ('R,note,L,tag\r\n2,"a,b",0,one\r\n2,"two\r\nlines",0\r\n'
                '3,,1,\r\n\r\n4,ok,2,last\r\n')
        result = self.run_csv(data, "--tol", "1e-10", "--times", "1", "1.5", "2", "2.5", "3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        expected = Path(__file__).with_name("results") / "overlap.json"
        self.assertEqual(result.stdout, expected.read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
