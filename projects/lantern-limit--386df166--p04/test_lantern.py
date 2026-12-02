import math
import unittest

from lantern import cells, closed_form, cross, measure, sub, tilt, tilt_scan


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

    def test_independent_cartesian_mesh(self):
        for s in (0, .25, .5, 1):
            pieces = []
            for a, b, c in cells(9, 19, s, True):
                pieces.append(math.hypot(*cross(sub(b,a), sub(c,a))) / 2)
            self.assertAlmostEqual(math.fsum(pieces), measure(9,19,s,True).area, places=11)

    def test_almost_aligned_angles(self):
        for n, m, s in [(4096, 4096**3, 1-1e-12), (4096,4096**3,1e-12),
                        (256,4096**3,1e-8), (256,4096**3,1-1e-8)]:
            result = measure(n, m, s)
            ratio, angle, _ = closed_form(n, m, s)
            self.assertTrue(math.isclose(result.angle_max_deg, angle, rel_tol=2e-10))
            self.assertTrue(math.isclose(result.area_ratio, ratio, rel_tol=2e-10))

    def test_direction_and_projection(self):
        critical = tilt(64,64**3,.5,-1,"coupled")
        self.assertEqual(critical.negative_faces, 2*64**4)
        for row in tilt_scan():
            self.assertTrue(math.isclose(row.signed_ratio,row.formula_ratio,abs_tol=1e-11))
            t = math.pi/row.n
            self.assertAlmostEqual(row.apex_radial_ratio,math.sin(t)/t*math.cos((2*row.shift-1)*t))
        for mode in ("global", "coupled"):
            row = tilt(7,55,.25,1,mode,full=True)
            self.assertAlmostEqual(row.signed_ratio,row.formula_ratio,places=12)
            self.assertAlmostEqual(row.signed_ratio,tilt(7,55,.25,1,mode).signed_ratio)

    def test_invalid(self):
        for args in [(2,5), (5,0), (7,1,float("nan")), (100,100_000,0.5,True)]:
            with self.assertRaises(ValueError):
                measure(*args)


if __name__ == "__main__":
    unittest.main()
