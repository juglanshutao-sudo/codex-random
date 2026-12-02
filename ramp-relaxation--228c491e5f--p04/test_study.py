import unittest

import numpy as np

import study


class Study(unittest.TestCase):
    def test_paired_bootstrap_preserves_exact_ratio(self):
        step = np.array([1., 4., 100.])
        ramp = .09 * step
        got = study.bootstrap(step, ramp, np.random.default_rng(9), count=13)
        np.testing.assert_allclose(got, .3)

    def test_three_way_decision_including_boundary(self):
        self.assertEqual(study.decision([[.5, .8]] * 4), "supported")
        self.assertEqual(study.decision([[.8, .9]] * 4), "inconclusive")
        self.assertEqual(study.decision([[.81, .9], [.2, .5]]), "refuted")

    def test_two_branches_both_count_and_equilibrium_ignored(self):
        fit = np.array([[100., 200.], [2.4, 1.2], [.6, 0.]])
        np.testing.assert_allclose(study.loss(fit), [.5, .5])
