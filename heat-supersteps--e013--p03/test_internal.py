import math
import unittest

from internal_errors import experiment, stage_orders


class InternalErrorTests(unittest.TestCase):
    def test_stage_permutations(self):
        orders = stage_orders(64, 8, .001)
        reference = sorted(orders["long_first"])
        self.assertEqual(sorted(orders["alternating"]), reference)
        self.assertEqual(sorted(orders["short_first"]), reference)

    def test_against_independent_scalar_probe(self):
        n, s, nu = 64, 8, .001
        # Scalar checkerboard: the stencil's eigenvalue is -4 n².
        sequence = [(0.5/n**2)/(1+nu-(1-nu)*math.cos((2*j-1)*math.pi/(2*s))) for j in range(s, 0, -1)]
        factors = [1-4*n**2*dt for dt in sequence]
        suffix = [math.prod(factors[j:]) for j in range(s+1)]
        self.assertEqual(max(range(s+1), key=lambda j: abs(suffix[j])), 4)
        self.assertAlmostEqual(max(abs(math.prod(factors[:j])) for j in range(s+1)), 1.)
        self.assertAlmostEqual(suffix[4], 5174.4145676, places=6)
        curves, replays = experiment(n, s, nu)
        short = [r for r in curves if r["order"] == "short_first"]
        for row, expected in zip(short, suffix):
            self.assertAlmostEqual(row["nyquist_signed_suffix"], expected, places=9)
        for row in replays:
            if row["order"] == "short_first" and row["frequency"] == n//2 and row["after_stage"] == 4:
                self.assertAlmostEqual(row["measured_signed"]/suffix[4], 1, places=7)


if __name__ == "__main__":
    unittest.main()
