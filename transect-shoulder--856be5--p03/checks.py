"""Unit and independent numerical checks for V1."""
import math
import unittest

import numpy as np

from model import Survey, fit, half_width, moment, observed_loglik, simulate


class ModelChecks(unittest.TestCase):
    def test_status(self):
        self.assertEqual(fit([],1,100)['status'],'empty')
        self.assertIsNone(fit([0,0],1,100)['corrected_per_km2'])
        flat = fit([60,70,80],10,100)
        self.assertEqual(flat['status'],'flat')
        self.assertEqual(flat['corrected_per_km2'],flat['strip_per_km2'])

    def test_integral(self):
        x = np.linspace(0,100,100001)
        for sigma in (10,50,130,1e5):
            self.assertAlmostEqual(float(np.trapezoid(np.exp(-.5*(x/sigma)**2),x)),
                                   half_width(100,sigma),places=8)

    def test_grid_moment(self):
        x = np.linspace(0,1,20001)
        for t in (1e-8,.0009,.001,2,25):
            f = np.exp(-t*x*x)
            self.assertAlmostEqual(np.trapezoid(f*x*x,x)/np.trapezoid(f,x),moment(t),places=8)

    def test_likelihood_maximum(self):
        y = np.array([2,11,14,25,66])
        fitted = fit(y,10,100)['sigma_m']
        def loss(s):
            return len(y)*math.log(half_width(100,s)) + .5*np.sum((y/s)**2)
        self.assertTrue(all(loss(fitted)<loss(fitted*k) for k in (.99,1.01)))

    def test_equal_intensity(self):
        y = np.array([1,46,61])
        self.assertAlmostEqual(observed_loglik(y,Survey()),observed_loglik(y,Survey(density=19.5,g0=1)))

    def test_seed_replay(self):
        first = simulate(Survey(),94)
        for a,b in zip(first,simulate(Survey(),94)):
            np.testing.assert_array_equal(a,b)

    def test_bad_data(self):
        for distances in ([110],[-1],[float('nan')]):
            with self.assertRaises(ValueError):
                fit(distances,3,100)


if __name__ == '__main__':
    unittest.main(verbosity=2)
