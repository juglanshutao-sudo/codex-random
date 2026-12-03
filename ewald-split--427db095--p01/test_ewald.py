import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

from ewald import REFERENCE, evaluate
from oracle import explicit_cell

ROOT = Path(__file__).resolve().parent


class EwaldTests(unittest.TestCase):
    def test_oracle_components(self):
        for b, r, k, length in ((1.3, 6, 6, 2), (.6, 2.5, 1.5, 4), (2.4, 1, 3.5, 1)):
            row = evaluate(length, b, r, k)
            oracle = explicit_cell(b, r, k, length)
            for value, control in zip((row.U_real, row.U_k, row.U_self), oracle):
                self.assertAlmostEqual(value, control, delta=2e-14)

    def test_closed_spheres_and_extinctions(self):
        for r, expected, active in [(0, 0, 0), (1, 6, 0), (math.sqrt(2), 18, 0),
                                    (math.nextafter(math.sqrt(3), 0), 18, 0),
                                    (math.sqrt(3), 18, 0),
                                    (math.nextafter(math.sqrt(3), math.inf), 26, 8)]:
            row = evaluate(2, 1, r, r)
            self.assertEqual((row.real_vectors, row.k_vectors, row.nonextinct_k_vectors),
                             (expected, expected, active))
            self.assertEqual(row.cost, 2*expected)

    def test_reference_and_saturation(self):
        for b in (.6, 1.3, 2.4):
            self.assertLess(evaluate(2, b, 12, 12).absolute_error, 1e-10)
        for b in (.5, .6, 1.3, 2.4, 3):
            a, z = (evaluate(2, b, radius, radius) for radius in (18, 20))
            for attr in ("U_real", "U_k"):
                self.assertLess(abs(getattr(a, attr)-getattr(z, attr)), 1e-12)
            self.assertLess(a.absolute_error, 1e-12)
        for r, k in ((1, 6), (6, 1)):
            row = evaluate(2, 1.3, r, k)
            self.assertGreater(row.absolute_error, 1e-5)
            self.assertAlmostEqual(row.M - REFERENCE, row.delta_M_real + row.delta_M_k,
                                   delta=2e-15)

    def test_energy_scale(self):
        a, z = (evaluate(length, 1.3, 3, 3) for length in (2, 4))
        self.assertEqual(a.M, z.M)
        for attr in ("U_real", "U_k", "U_self", "U_cell"):
            self.assertEqual(getattr(a, attr), 2*getattr(z, attr))
        self.assertAlmostEqual(-z.U_cell * (z.length/2)/4, z.M)

    def test_cli(self):
        cmd = [sys.executable, "-B", str(ROOT / "ewald.py")]
        happy = subprocess.run(cmd + ["--real", "0", "--reciprocal", "0"],
                               check=True, capture_output=True, text=True)
        self.assertEqual(json.loads(happy.stdout)["cost"], 0)
        for key, bad in (("--length", "0"), ("--b", "nan"), ("--real", "-1"),
                         ("--reciprocal", "inf"), ("--reciprocal", "25")):
            fail = subprocess.run(cmd + [key, bad], capture_output=True, text=True)
            self.assertEqual(fail.returncode, 2)
            self.assertIn("must be finite and in", fail.stderr)


if __name__ == "__main__":
    unittest.main()
