import unittest

import numpy as np

from circles import distances, fit_circles
from sensitivity import curvature_residual, from_line


class CircleTests(unittest.TestCase):
    def test_three_noncollinear_points(self):
        # Three points on the circle (x−3)^2 + (y+2)^2 = 25.
        for fit in fit_circles([[8, -2], [3, 3], [-2, -2]]):
            self.assertEqual(fit.status, "ok")
            np.testing.assert_allclose([fit.x, fit.y, fit.radius], [3, -2, 5], atol=1e-12)
            self.assertLess(fit.rms, 1e-12)

    def test_extreme_coordinate_scales(self):
        angles = np.linspace(0., 2*np.pi, 300, endpoint=False)
        points = np.column_stack([np.cos(angles), np.sin(angles)])
        for scale in [1., 1e306, 1e-306]:
            for f in fit_circles(points * scale):
                self.assertEqual(f.status, "ok")
                self.assertAlmostEqual(f.radius / scale, 1., places=10)
                self.assertAlmostEqual(f.line_rms / scale, 2**-.5, places=10)

    def test_line_competition_and_condition(self):
        points = np.loadtxt("evidence/worst_finite_points.csv", delimiter=",", skiprows=1)
        f = fit_circles(points)[1]
        self.assertEqual(f.status, "ok")
        self.assertIn("weak_radius", f.diagnostics)
        self.assertIn("line_competitive", f.diagnostics)
        self.assertLessEqual(f.line_rms, f.rms)
        self.assertGreater(f.radius, 1e3)

    def test_collinear_and_repeated(self):
        for cloud in [[[1, 1], [2, 3], [3, 5]], [[3, 5]] * 5]:
            self.assertEqual([f.status for f in fit_circles(cloud)], ["degenerate"] * 2)

    def test_translation_scale(self):
        cloud = np.array([[0., 0.], [1., .3], [1.3, .9], [.8, 1.2], [.2, .9]])
        for first, moved in zip(fit_circles(cloud), fit_circles(120 * cloud + 1e7)):
            self.assertEqual(moved.status, "ok")
            np.testing.assert_allclose([moved.x-1e7, moved.y-1e7, moved.radius],
                                       120 * np.array([first.x, first.y, first.radius]), atol=1e-7)

    def test_reduced_jacobian(self):
        data = np.array([[1., -1.], [0., .4], [-.3, .7], [.2, -.4]])
        c = np.array([.75, -1.4])
        _, _, u = distances(data, c)
        def residual(z):
            d = np.linalg.norm(z - data, axis=1)
            return d - d.mean()
        d = 1e-6 * np.eye(2)
        numeric = np.stack([(residual(c+v)-residual(c-v))/2e-6 for v in d], axis=1)
        np.testing.assert_allclose(u-u.mean(axis=0), numeric, atol=4e-10)

    def test_output_outside_float_range(self):
        huge_arc = [[0, 0], [1e308, 1e306], [1.5e308, 3e306]]
        for f in fit_circles(huge_arc):
            self.assertEqual(f.status, "outside_float_range")

    def test_signed_curvature_chart(self):
        points = np.array([[1., 2.], [-2., .5], [.6, 1.5]])
        normal = np.array([np.cos(.3), np.sin(.3)])
        for k in [-.4, .6]:
            residual = curvature_residual([.3, .25, k], points)
            center = (.25 + 1/k) * normal
            direct = np.sign(k) * (np.linalg.norm(points - center, axis=1) - abs(1/k))
            np.testing.assert_allclose(residual, direct, atol=1e-13)
        np.testing.assert_allclose(curvature_residual([.3, .25, 0.], points), .25 - points @ normal)
        arc = np.linspace(-.6, .6, 20)
        fit = from_line(7 * np.column_stack((np.cos(arc),np.sin(arc))))
        self.assertAlmostEqual(fit["curvature_fit_radius"], 7., places=9)

    def test_invalid(self):
        for cloud in [[], [[1, 2]], [[1., 2.], [3., 5.], [1, np.nan]]]:
            with self.assertRaises(ValueError):
                fit_circles(cloud)


if __name__ == "__main__":
    unittest.main()
