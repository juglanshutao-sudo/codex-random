import math
import unittest
from decimal import Decimal, localcontext

from interpolate import interpolate, layout, runge


def direct_lagrange(nodes, values, x):
    with localcontext() as ctx:
        ctx.prec = 90
        points = list(map(Decimal.from_float, nodes))
        query = Decimal.from_float(x)
        answer = Decimal(0)
        for i, node in enumerate(points):
            term = Decimal.from_float(values[i])
            for j, other in enumerate(points):
                if i != j:
                    term *= (query - other) / (node - other)
            answer += term
        return float(answer)


class Interpolation(unittest.TestCase):
    def test_node_recovery_and_nearby_values(self):
        for name in ("uniform", "lobatto"):
            grid = layout(name, 24)
            ys = tuple(map(runge, grid.nodes))
            for x, y in zip(grid.nodes, ys):
                self.assertEqual(interpolate(grid.basis(x), ys), y)
                near = math.nextafter(x, 0.5 if x != 0.5 else 0)
                self.assertAlmostEqual(interpolate(grid.basis(near), ys), y, delta=1e-8)

    def test_classic_product_oracle(self):
        for n in (4, 8, 16, 24):
            for name in ("uniform", "lobatto"):
                grid = layout(name, n)
                ys = tuple(map(runge, grid.nodes))
                for x in (-0.987, -0.925, 0.013, 0.5, 0.97):
                    answer = interpolate(grid.basis(x), ys)
                    oracle = direct_lagrange(grid.nodes, ys, x)
                    self.assertAlmostEqual(answer, oracle, delta=2e-9 * max(abs(oracle), 1))

    def test_cubic(self):
        def cubic(x):
            return ((x - 2) * x + 0.5) * x + 1

        for name in ("uniform", "lobatto"):
            grid = layout(name, 8)
            y = tuple(map(cubic, grid.nodes))
            for i in range(501):
                x = i / 250 - 1
                self.assertAlmostEqual(interpolate(grid.basis(x), y), cubic(x), delta=2e-14)

    def test_signed_noise_and_constant_direction(self):
        for name in ("uniform", "lobatto"):
            b = layout(name, 24).basis(0.983)
            signed = [math.copysign(1, v) for v in b]
            self.assertEqual(interpolate(b, signed), math.fsum(map(abs, b)))
            self.assertAlmostEqual(math.fsum(b), 1.0, delta=2e-10)

    def test_input_errors(self):
        for x in (math.nan, math.inf, -math.inf, 1e20, math.nextafter(1, 2)):
            with self.assertRaises(ValueError):
                layout("uniform", 24).basis(x)
        for degree in (0, 25, 2.5, True):
            with self.assertRaises(ValueError):
                layout("uniform", degree)
        with self.assertRaises(ValueError):
            layout("unknown", 8)
        with self.assertRaises(ValueError):
            interpolate((1.0, 2.0), (1.0,))


if __name__ == "__main__":
    unittest.main()
