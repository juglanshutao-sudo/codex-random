import unittest
import itertools
import numpy as np
from numpy.testing import assert_allclose
from scipy.integrate import quad
from scipy.special import ndtr

from gini import LAWS, estimate, truth


def brute(values):
    x = np.asarray(values, dtype=float)
    if x.sum() == 0:
        return 0.
    return np.abs(x[:, None] - x[None, :]).sum() / (2 * len(x) * x.sum())


class EstimatorTests(unittest.TestCase):
    def test_explicit_delete_and_exact_pairwise(self):
        for n in (3, 4, 5):
            for row in itertools.product((0., 1., 3.), repeat=n):
                x = np.array(row)
                value = brute(x)
                expected = n*value - (n-1)*np.mean([brute(np.delete(x,i)) for i in range(n)])
                actual = estimate(x[None, :])
                assert_allclose(actual[0], [value, value*n/(n-1), expected], atol=2e-13)

    def test_huge_income_and_invariance(self):
        for x in ([.3, 1., 4., 1e17], [2., 2., 2., 2.], [0., 0., 0., 3.]):
            x = np.array(x)
            base = estimate(x[None,:])[0]
            assert_allclose(estimate((x[::-1]*29.)[None,:])[0], base, atol=1e-14)
            explicit = len(x)*brute(x) - (len(x)-1)*np.mean([brute(np.delete(x,i)) for i in range(len(x))])
            self.assertAlmostEqual(base[-1], explicit)

    def test_deleting_dominant_income_preserves_survivor_ratios(self):
        for exponent in (200, 300):
            values = [10.0**-exponent, 2*10.0**-exponent, 10.0**exponent]
            self.assertAlmostEqual(estimate([values])[0, 2], 11/9)

    def test_single_observed_positive_is_special(self):
        assert_allclose(estimate(np.array([[0.,0.,0.,3.]]))[0], [.75,1.,1.5])
        assert_allclose(estimate(np.zeros((1,8))), 0.)

    def test_household_influence_preserves_input_order_and_zero_domain(self):
        from gini import explain_deletions
        values = [3., 0., 1., 3.]
        rows = explain_deletions(values)
        for i, row in enumerate(rows):
            remaining = np.delete(values, i)
            self.assertEqual(row["row"], i+1)
            self.assertAlmostEqual(row["gini_without"], brute(remaining))
        self.assertAlmostEqual(np.mean([row["pseudovalue"] for row in rows]),
                               estimate([values])[0, 2])
        self.assertIsNone(explain_deletions([0, 1])[1]["pseudovalue"])

    def test_reject_unsupported_sample(self):
        for bad in ([[1]], [[1,-1]], [[1,float('nan')]], [[0,float('inf')]], [1,2]):
            with self.assertRaises(ValueError):
                estimate(np.array(bad))

    def test_independent_survival_integral(self):
        for family, param, p in LAWS.values():
            if family == 'pareto':
                surv = lambda x: 1 if x<=1 else x**(-param)
                mean = param/(param-1)
            else:
                surv = lambda x: ndtr(-np.log(x)/param)
                mean = np.exp(param**2/2)
            half = quad(lambda x: ((1-p)*surv(x))**2, 0, 1)[0]
            rest = quad(lambda x: ((1-p)*surv(x))**2, 1, np.inf)[0]
            self.assertAlmostEqual(1-(half+rest)/(mean*(1-p)), truth(family,param,p), places=8)

if __name__ == '__main__':
    unittest.main()
