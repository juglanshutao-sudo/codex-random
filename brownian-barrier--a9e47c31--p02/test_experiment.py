import math
import unittest

import numpy as np
import experiment as e


class BarrierTests(unittest.TestCase):
    def test_bridge_at_and_below_barrier(self):
        points = np.array([[0., 0.], [0., 1.], [0., 2.]])
        hit, weight = e.scores(points, 1., 1.)
        np.testing.assert_array_equal(hit, [0, 1, 1])
        np.testing.assert_allclose(weight, [math.exp(-2), 1, 1])

    def test_intervals_and_tiny_weights(self):
        path = np.array([[0., 0., 0.]])
        _, weights = e.scores(path, 1., 0.5)
        self.assertAlmostEqual(weights[0], 1 - (1 - math.exp(-4))**2)
        _, small = e.scores(path, 5., 1.)
        self.assertTrue(np.isclose(small[0], 2*math.exp(-50), rtol=1e-12, atol=0))

    def test_reflection_oracle(self):
        for mu in [-2., 0., 2.]:
            # Integrate the one-interval estimator independently against
            # the endpoint density; touching has measure zero.
            x = np.linspace(-10, 10, 200001)
            q = np.ones_like(x)
            below = x < 1
            q[below] = np.exp(-2 * (1 - x[below]))
            density = np.exp(-0.5*(x - mu)**2) / math.sqrt(2*math.pi)
            self.assertAlmostEqual(e.continuous(1., mu, 1., 1.), np.trapezoid(q*density, x), places=7)
        self.assertEqual(e.continuous(1., 1000., 1., 1.), 1.)

    def test_paired_uncertainty(self):
        samples = np.array([0.0, 0.25, 0.5, 0.0])
        total, square = e.moments(samples)
        mean, se = e.mean_se(total, square, len(samples))
        self.assertAlmostEqual(mean, np.mean(samples))
        self.assertAlmostEqual(se, np.std(samples, ddof=1) / 2)

    def test_change_of_length_unit(self):
        settings = dict(seed=41, paths=64, grids=[1, 4], mu=0., horizon=1.)
        usual = e.replicate(barriers=[1.], sigma=1., **settings)
        for scale in [1e-200, 1e200]:
            scaled = e.replicate(barriers=[scale], sigma=scale, **settings)
            for original, converted in zip(usual, scaled):
                for field in ('discrete_count', 'bridge_sum', 'gap_square_sum'):
                    self.assertEqual(original[field], converted[field])
            self.assertEqual(e.continuous(scale, 0., scale, 1.), e.continuous(1., 0., 1., 1.))

    def test_seed_replay_and_nested_grid(self):
        params = dict(paths=40, grids=[1, 4], barriers=[0.5], mu=0., sigma=1., horizon=1.)
        first = e.replicate(17, **params)
        self.assertEqual(first, e.replicate(17, **params))
        self.assertLessEqual(first[0]['discrete_count'], first[1]['discrete_count'])


if __name__ == '__main__':
    unittest.main()
