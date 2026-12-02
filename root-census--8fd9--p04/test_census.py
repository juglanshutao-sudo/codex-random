import json
from pathlib import Path
import subprocess
import sys
import unittest
from fractions import Fraction as F
from census import isolate, scan
from experiment import cases, product, verify
from polynomial import Work, poly, square_free, sturm


class CensusTest(unittest.TestCase):
    def test_all_analytical_answers(self):
        for family, case, p, a, b, expected in cases():
            with self.subTest(case=(family,case)):
                verify(isolate(p, a, b, F(1, 1024)), expected, F(1, 1024))

    def test_oracle_rejects_incomplete_certificates_and_wrong_total(self):
        width = F(1, 1024)
        _, _, polynomial, left, right, expected = next(cases())
        result = isolate(polynomial, left, right, width)
        for changed in [dict(result, roots=[]), dict(result, with_multiplicity=-1)]:
            with self.subTest(changed=changed), self.assertRaises((AssertionError, ValueError)):
                verify(changed, expected, width)

    def test_reference_chain(self):
        expected = [poly(q) for q in [[-3,1,-2,1], [1,-4,3], [F(25,9), F(2,9)], [F(-2079,4)]]]
        self.assertEqual(sturm(expected[0], Work()), tuple(expected))

    def test_factorization_reconstructs(self):
        p = product(((-1, 2), 6), ((5, 1), 4), ((1, 0, 1), 2))
        _, groups = square_free(p, Work())
        self.assertEqual(product(*groups), tuple(v/p[-1] for v in p))

    def test_singleton_and_zero(self):
        p = poly([-2, 1])
        for point, expected in [(F(2), 1), (F(3), 0)]:
            self.assertEqual(isolate(p, point, point, F(1))["distinct"], expected)
            self.assertEqual(scan(p, point, point, 8)["detected"], expected)
        for routine in (isolate, scan):
            with self.assertRaises(ValueError):
                routine((), F(0), F(1), 1)

    def test_scan_nodes_and_cost(self):
        p = product(((0, 1), 2), ((-1, 1), 2), ((-1, 2), 3))
        result = scan(p, F(0), F(1), 8)
        self.assertEqual(result["detected"], 3)
        self.assertEqual(result["work"]["horner_steps"], 9 * 7)

    def test_cli(self):
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("census.py"))]
        run = subprocess.run(cmd + ["--coeffs=9,-6,1"], capture_output=True, check=True)
        result = json.loads(run.stdout)
        self.assertEqual(result["exact"]["with_multiplicity"], 2)
        self.assertEqual(result["scan"]["detected"], 0)
        for opts in [["--coeffs=0"], ["--coeffs=1", "--width=0"], ["--coeffs=1", "--left=2"]]:
            self.assertEqual(subprocess.run(cmd+opts, capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
