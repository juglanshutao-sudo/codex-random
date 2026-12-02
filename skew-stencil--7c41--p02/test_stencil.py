import math
import subprocess
import sys
import json
import unittest
from fractions import Fraction as F

import numpy as np

from stencil import inspect, weights


class StencilTests(unittest.TestCase):
    def test_moments_and_mirror(self):
        for nodes in ([-5, -2, 0, 1, 6], [0.21, 0.39, 0.85], [4, 5]):
            for target in (0.0, 0.5, 2.0):
                w = weights(nodes, target)
                for k in range(len(nodes)):
                    self.assertEqual(sum(q*(F(x)-F(target))**k for q,x in zip(w,nodes)), int(k == 1))
                self.assertEqual(weights([-x for x in nodes], -target), [-q for q in w])

    def test_numpy_three_points(self):
        for x in ([-1.4,-0.2,3.1], [2,2.01,3], [0,2,4]):
            y = [math.sin(v) for v in x]
            ours = inspect(x,x[1],y,0)["estimate"]
            self.assertAlmostEqual(ours, np.gradient(y,x)[1], places=12)

    def test_collapsed(self):
        with self.assertRaisesRegex(ValueError, "coincide"):
            weights([1, 1+1e-18, 2], 1)

    def test_constant_and_quadratic(self):
        self.assertEqual(inspect([-1,0,2],0,[5,5,5],0)["estimate"],0)
        self.assertLess(abs(inspect([-1,0,2],0,[1,0,4],0)["estimate"]),1e-14)

    def test_decimal_exponent_on_command_line(self):
        process = subprocess.run(
            [sys.executable, "skew.py", "inspect", "--nodes", "-1", "0", "1",
             "--target", "0", "--values", "-2e-3", "0", "2e-3"],
            text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(process.stdout)["estimate"], 0.002)

    def test_intermediate_overflow(self):
        self.assertEqual(inspect([-1,0,1],0,[1e308,-1e308,1e308],0)["estimate"],0)
        with self.assertRaisesRegex(ValueError, "exceeds binary64"):
            inspect([0, 0.25], 0, [-1e308, 1e308], 0)

    def test_failures(self):
        for eps in (-1,float("nan")):
            with self.assertRaises(ValueError):
                inspect([0,1],1,[2,4],eps)
        with self.assertRaises(ValueError):
            inspect([0,1],1,[2],0)
        with self.assertRaises(ValueError):
            inspect([0,float("inf")],1,[2,4],0)


if __name__ == "__main__":
    unittest.main()
