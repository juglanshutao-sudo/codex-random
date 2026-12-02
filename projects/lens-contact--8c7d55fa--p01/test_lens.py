import math
import unittest
from fractions import Fraction as F
import mpmath as mp

from lens import area, segment, reference


class GeometryTests(unittest.TestCase):
    def test_external_ulp(self):
        d = math.nextafter(2.0, 0)
        expected = reference(F(1), F(1), F(d), 100)
        self.assertGreater(expected, 0)
        self.assertLess(abs(area(1, 1, d) / float(expected) - 1), 2e-14)
        self.assertEqual(area(1, 1, 2), 0)
        self.assertEqual(area(1, 1, math.nextafter(2, math.inf)), 0)

    def test_known_lenses(self):
        expected = 2 * math.pi / 3 - math.sqrt(3) / 2
        self.assertAlmostEqual(float(reference(F(1), F(1), F(1), 60)), expected)
        for method in ("acos", "atan2", "series"):
            self.assertAlmostEqual(area(1, 1, 1, method), expected)
            self.assertEqual(area(1, .25, .75, method), math.pi / 16)
            self.assertEqual(area(1, .25, 0, method), math.pi / 16)

    def test_symmetry_and_homogeneity(self):
        for r in (.015625, .5, 1.):
            d = math.nextafter(1 + r, 0)
            nominal = area(1, r, d)
            self.assertEqual(nominal, area(r, 1, d))
            for e in (-200, 200):
                s = 2.**e
                self.assertEqual(area(s, s*r, s*d), math.ldexp(nominal, 2*e))

    def test_transition(self):
        with mp.workdps(80):
            for t in (.001, math.nextafter(.125, 0), .125, math.nextafter(.125, 1)):
                theta = mp.mpf(t)
                want = theta - mp.sin(theta) * mp.cos(theta)
                self.assertLess(float(abs(segment(t, True) / want - 1)), 2e-14)

    def test_invalid_data(self):
        for args in [(0, 1, 1), (1, 1, -1), (float('nan'), 1, 1), (1, float('inf'), 1)]:
            with self.assertRaises(ValueError):
                area(*args)
