import math
import unittest

from lantern import cells, closed_form, measure


class Geometry(unittest.TestCase):
    def test_all_faces_and_seam(self):
        for n, m in [(3, 1), (5, 4), (8, 9), (12, 31)]:
            for shift in (0, 0.25, 0.5, 1):
                with self.subTest(n=n, m=m, shift=shift):
                    self.assertEqual(sum(1 for _ in cells(n, m, shift, True)), 2*n*m)
                    full, reduced = measure(n, m, shift, True), measure(n, m, shift)
                    area, angle, projected = closed_form(n, m, shift)
                    for actual, expected in [(full.max_edge, reduced.max_edge),
                                             (full.area, reduced.area),
                                             (full.angle_max_deg, angle),
                                             (full.area_ratio, area),
                                             (full.projected_ratio, projected)]:
                        self.assertAlmostEqual(actual, expected, places=10)

    def test_hexagonal_prism(self):
        full = measure(6, 4, 0, True)
        self.assertAlmostEqual(full.area, 6)
        self.assertAlmostEqual(full.angle_max_deg, 0)
        self.assertAlmostEqual(full.max_edge, math.hypot(1, 0.25))

    def test_preregistered_paths(self):
        n = 256
        a, b, c = [measure(n, n**k) for k in (1, 2, 3)]
        self.assertLess(abs(a.area_ratio-1), 0.001)
        self.assertLess(abs(b.area_ratio-math.hypot(1, math.pi**2/2)), 0.001)
        self.assertGreater(c.area_ratio, 1200)
        self.assertLess(max(x.max_edge for x in (a,b,c)), 0.025)
        for x in (a,b,c):
            self.assertAlmostEqual(x.area_ratio, x.formula_ratio, places=8)
            self.assertAlmostEqual(x.projected_ratio, math.sin(math.pi/n)/(math.pi/n))

    def test_invalid(self):
        for args in [(2,5), (5,0), (7,1,float("nan")), (100,100_000,0.5,True)]:
            with self.assertRaises(ValueError):
                measure(*args)


if __name__ == "__main__":
    unittest.main()
