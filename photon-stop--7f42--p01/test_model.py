import unittest

import numpy as np

from model import Operator, poisson_loss, richardson_lucy, split_counts


class OperatorChecks(unittest.TestCase):
    def test_adjoint_and_mass_for_asymmetric_psf(self):
        psf = np.array([[0, 1, 0], [0, 3, 0], [1, 0, 0]])
        op = Operator((13, 12), psf)
        rng = np.random.default_rng(11)
        a, b = rng.random((2, 13, 12))
        self.assertAlmostEqual(op.forward(a).sum(), a.sum(), places=11)
        self.assertAlmostEqual((op.forward(a)*b).sum(), (a*op.adjoint(b)).sum(), places=11)
        impulse = np.zeros_like(a)
        impulse[5, 6] = 1
        np.testing.assert_allclose(op.forward(impulse)[4:7, 5:8], psf/psf.sum(), atol=1e-15)

    def test_flat_field_and_zero_counts(self):
        op = Operator.gaussian((12, 13), 1.5)
        for rate in (0., 4.):
            counts = np.full((12, 13), rate)
            for _, estimate, expected in richardson_lucy(counts, op, (1, 4, 16)):
                np.testing.assert_allclose(estimate, counts, atol=1e-12)
                np.testing.assert_allclose(expected, counts, atol=1e-12)
                self.assertGreaterEqual(estimate.min(), 0.)

    def test_split_conservation_and_exposure(self):
        rng = np.random.default_rng(9)
        counts = rng.poisson(15, size=100_000)
        fit, test = split_counts(counts, rng)
        np.testing.assert_array_equal(fit + test, counts)
        self.assertAlmostEqual(fit.mean(), 12., delta=.05)
        self.assertAlmostEqual(test.mean(), 3., delta=.03)
        self.assertAlmostEqual(np.cov(fit, test)[0, 1], 0., delta=.08)

    def test_poisson_loss_zero_conventions(self):
        self.assertAlmostEqual(float(poisson_loss(np.zeros((2, 2)), np.zeros((2, 2)))), 0.)
        self.assertTrue(np.isinf(poisson_loss(np.ones((2, 2)), np.zeros((2, 2)))))

    def test_invalid_counts_and_psf(self):
        with self.assertRaises(ValueError):
            split_counts(np.array([[1.5]]), np.random.default_rng(11))
        for psf in (np.ones((2, 2)), np.zeros((3, 3)), np.array([[-1., 2., 1.]])):
            with self.assertRaises(ValueError):
                Operator((10, 10), psf)


if __name__ == '__main__':
    unittest.main()
