import math
import unittest

from catenary import Span, solve


class ShapeTests(unittest.TestCase):
    def check_constructed(self, a, vertex, width, offset=3.5):
        u0, u1 = -vertex/a, (width-vertex)/a
        case = Span(0, offset+a*math.cosh(u0), width, offset+a*math.cosh(u1),
                    a*(math.sinh(u1)-math.sinh(u0)), 3.75)
        curve = solve(case)
        self.assertAlmostEqual(curve.a, a, places=10)
        self.assertAlmostEqual(curve.vertex_x, vertex, places=9)
        for row in curve.marks(16):
            argument = (row.x_m-vertex)/a
            self.assertAlmostEqual(row.y_m, offset+a*math.cosh(argument), places=10)
            self.assertAlmostEqual(row.s_m, a*(math.sinh(argument)-math.sinh(u0)), places=10)
            self.assertAlmostEqual(row.tension_N, 3.75*a*math.cosh(argument), places=10)
        self.assertAlmostEqual(curve.supports()[0]["ry_N"], -3.75*a*math.sinh(u0), places=10)
        self.assertAlmostEqual(curve.supports()[1]["ry_N"], 3.75*a*math.sinh(u1), places=10)
        return curve

    def test_exact_symmetric(self):
        c = self.check_constructed(1, 1, 2)
        self.assertAlmostEqual(c.max_sag()[1], math.cosh(1)-1)

    def test_asymmetric_internal(self):
        self.check_constructed(2, 1, 4)

    def test_external_both_directions(self):
        for vertex, location in [(-1, 'left'), (5, 'right')]:
            c = self.check_constructed(3, vertex, 4)
            self.assertEqual(c.lowest()[0], location)
            self.assertGreater(c.max_sag()[1], 0)
            self.assertLess(min(row['ry_N'] for row in c.supports()), 0)

    def test_near_taut_inclined_next_float(self):
        c = solve(Span(0, 0, 3, 4, math.nextafter(5., math.inf), 10))
        self.assertGreater(c.a, 1e6)
        points = list(c.marks(100))
        self.assertAlmostEqual(points[-1].x_m, 3, places=10)
        self.assertAlmostEqual(points[-1].y_m, 4, places=10)
        self.assertTrue(all(b.x_m > a.x_m for a, b in zip(points, points[1:])))
        self.assertGreater(c.max_sag()[1], 0)

    def test_invalid_model(self):
        for params in [(0,0,3,4,5,1),(0,0,3,4,4,1),(0,0,0,1,2,1),
                       (0,0,2,0,3,0),(0,0,2,0,math.inf,2)]:
            with self.subTest(params=params), self.assertRaises(ValueError):
                solve(Span(*params))
