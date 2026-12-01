import unittest

import numpy as np

from circles import distances, fit_circles


class CircleTests(unittest.TestCase):
    def test_three_noncollinear_points(self):
        # Three points on the circle (x−3)^2 + (y+2)^2 = 25.
        for fit in fit_circles([[8, -2], [3, 3], [-2, -2]]):
            self.assertEqual(fit.status, "ok")
            np.testing.assert_allclose([fit.x, fit.y, fit.radius], [3, -2, 5], atol=1e-12)
            self.assertLess(fit.rms, 1e-12)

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

    def test_invalid(self):
        for cloud in [[], [[1, 2]], [[1., 2.], [3., 5.], [1, np.nan]]]:
            with self.assertRaises(ValueError):
                fit_circles(cloud)


if __name__ == "__main__":
    unittest.main()
