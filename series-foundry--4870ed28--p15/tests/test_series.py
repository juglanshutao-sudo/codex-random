import copy
import math
import random
import unittest
from fractions import Fraction
from pathlib import Path

import series as s


def jet(coefficients, precision):
    return {"coefficients": coefficients, "precision": precision}


def case(f, op="revert", g=None, n=None):
    spec = {"operation": op, "f": f}
    if g is not None:
        spec["g"] = g
    if n is not None:
        spec["precision"] = n
    return spec


class Foundry(unittest.TestCase):
    def test_catalan_formula(self):
        spec = case(jet([0, 1, -1], 26))
        cert = s.solve(spec)
        expected = ["0"] + [str(math.comb(2*i, i) // (i+1)) for i in range(25)]
        self.assertEqual(cert["coefficients"], expected)
        s.verify(spec, cert)

    def test_sage(self):
        spec = s.read(Path(__file__).resolve().parents[1] / "examples/sage.json")
        cert = s.solve(spec)
        self.assertEqual(cert["coefficients"], ["0", "1/2", "-3/8", "9/16", "-131/128"])
        self.assertEqual(cert["steps"][3]["known"], "131/64")
        s.verify(spec, cert)

    def test_random_bidirectional_and_projection(self):
        rng = random.Random(1612)
        for trial in range(55):
            p = rng.randint(2, 10)
            a = [0, str(Fraction(rng.choice([-3, -2, 1, 5]), 3))]
            a += [str(Fraction(rng.randrange(-4, 5), rng.randrange(1, 5))) for _ in range(p-2)]
            spec = case(jet(a, p))
            cert = s.solve(spec)
            s.verify(spec, cert)
            for key in ("f_of_g", "g_of_f"):
                self.assertEqual(cert[key], ["0", "1"] + ["0"] * (p-2))
            small = case(jet(a, p), n=rng.randint(1, p))
            short = s.solve(small)
            s.verify(small, short)
            self.assertEqual(short["coefficients"], cert["coefficients"][:small["precision"]])

    def test_exact_quotient_operations(self):
        f = jet(["1/2", 1], 3)
        g = jet([1, -1], 2)
        for op, out in (("add", ["3/2", "0"]), ("subtract", ["-1/2", "2"]),
                        ("multiply", ["1/2", "1/2"])):
            self.assertEqual(s.solve(case(f, op, g))["coefficients"], out)
        unit = s.solve(case(jet([2, 1], 5), "reciprocal"))
        self.assertEqual(unit["coefficients"], ["1/2", "-1/4", "1/8", "-1/16", "1/32"])
        self.assertEqual(unit["f_times_g"], ["1", "0", "0", "0", "0"])

    def test_precisions(self):
        empty = jet([], 3)
        self.assertEqual(s.solve(case(empty, "multiply", jet([], 4)))["precision"], 7)
        self.assertEqual(s.solve(case(empty, "compose", jet([], 4)))["precision"], 12)
        f, g = jet([1, 0, "1/2"], 4), jet([0, 0, 1], 5)
        self.assertEqual(s.solve(case(f, "compose", g))["coefficients"],
                         ["1", "0", "0", "0", "1/2", "0", "0"])
        changed = s.solve(case(f, "compose", jet([0, 0, 1, 0, 0, 1], 6)))
        self.assertEqual(changed["precision"], 8)
        self.assertEqual(changed["coefficients"][-1], "1")
        with self.assertRaisesRegex(s.Invalid, "guaranteed precision 7"):
            s.solve(case(f, "compose", g, 8))

    def test_invalid_domains(self):
        illegal = (
            case(jet([1, 1], 2)), case(jet([0, 0, 1], 3)), case(jet([], 1)),
            case(jet([0, 1], 3), "reciprocal"), case(jet([1], 3), "compose", jet([1], 2)),
            case(jet([0, 1], 2), n=3), case(jet([0, "1/0"], 2)),
            case(jet([0, 1], True)), case(jet([0, 1], 1)), case(jet([0, 0.1], 2)),
            case(jet([0, 1], 2), n=0))
        for spec in illegal:
            with self.subTest(spec=spec), self.assertRaises(s.Invalid):
                s.solve(spec)

    def test_certificate_tampering(self):
        spec = case(jet([0, 1, -1], 6))
        for field in ("known", "linear", "target", "coefficient", "degree"):
            cert = s.solve(spec)
            cert["steps"][1][field] = "999"
            with self.assertRaisesRegex(s.Invalid, "degree 2"):
                s.verify(spec, cert)
        for field in ("coefficients", "g_of_f", "f_of_g"):
            cert = s.solve(spec)
            cert[field][1] = "2"
            with self.assertRaises(s.Invalid):
                s.verify(spec, cert)
        other = copy.deepcopy(spec)
        other["f"]["coefficients"][1] = 2
        with self.assertRaises(s.Invalid):
            s.verify(other, s.solve(spec))


if __name__ == "__main__":
    unittest.main()
