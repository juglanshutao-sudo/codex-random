import math
import unittest

from calibration import Design, Line, Point, fits


class CalibrationTests(unittest.TestCase):
    def test_known_line_with_ties(self):
        points = [Point(x, 2 - 3 * x, False) for x in (0, 0, 1, 3, 3, 4)]
        for line in fits(points).values():
            self.assertAlmostEqual(line.intercept, 2)
            self.assertAlmostEqual(line.slope, -3)

    def test_degenerate(self):
        for points in ([], [Point(1, 2, False)], [Point(1, 0, False), Point(1, 1, False)],
                       [Point(0, math.nan, False), Point(1, 2, False)]):
            with self.assertRaises(ValueError):
                fits(points)

    def test_rmse_by_exact_quadrature(self):
        line = Line(-0.25, -1.75)
        errors = [(line.at(x) - (0.5 + 1.5 * x)) ** 2 for x in (-1, 0, 1)]
        self.assertAlmostEqual(line.rmse() ** 2, (errors[0] + 4 * errors[1] + errors[2]) / 6)

    def test_signed_residual_pairing(self):
        for seed in range(100):
            design = Design.generate(seed)
            for k in (8, 14, 22):
                vertical = design.sample("vertical", k)
                bad = design.sample("bad", k)
                self.assertEqual(k, sum(p.moved_or_shifted for p in bad))
                for a, b in zip(vertical, bad):
                    self.assertEqual(a.moved_or_shifted, b.moved_or_shifted)
                    self.assertAlmostEqual(a.y - (0.5 + 1.5*a.x), b.y - (0.5 + 1.5*b.x), places=11)


if __name__ == "__main__":
    unittest.main()
