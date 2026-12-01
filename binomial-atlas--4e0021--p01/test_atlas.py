import math
import unittest
from statistics import NormalDist

import numpy as np
from scipy.integrate import quad

from atlas import audit, evaluate, intervals


class CoverageTests(unittest.TestCase):
    def test_wald_singletons_and_plateau(self):
        bounds = intervals(1, .95, "wald")
        np.testing.assert_array_equal(bounds, [[0, 0], [1, 1]])
        np.testing.assert_array_equal(evaluate(bounds, [0, .25, 1])[0], [1, 0, 1])
        witness = audit(bounds, 0., 1.)
        self.assertEqual(witness["witness_kind"], "plateau")
        self.assertEqual(witness["infimum"], 0)

    def test_wilson_closed_jump(self):
        bounds = intervals(1, .95, "wilson")
        cut = bounds[1, 0]
        coverage, _ = evaluate(bounds, [np.nextafter(cut, 0), cut])
        self.assertAlmostEqual(coverage[0], 1-cut)
        self.assertEqual(coverage[1], 1.)
        witness = audit(bounds, 0, 1)
        self.assertIn(witness["witness_kind"], ("left_limit", "right_limit"))
        self.assertAlmostEqual(witness["infimum"], 1-cut)
        self.assertEqual(witness["witness_point_coverage"], 1.)

    def test_decimal_clopper_pearson_jump_and_adjacent_values(self):
        bounds = intervals(1, .95, "clopper-pearson")
        np.testing.assert_array_equal(bounds, [[0., .975], [.025, 1.]])
        points = [np.nextafter(.025, 0), .025, .975, np.nextafter(.975, 1)]
        coverage, _ = evaluate(bounds, points)
        self.assertLess(coverage[0], 1.)
        self.assertEqual(list(coverage[1:3]), [1., 1.])
        self.assertLess(coverage[3], 1.)
        self.assertEqual(audit(bounds, .025, .026)["infimum"], 1.)
        # At confidence .92, two successes in two trials have lower limit sqrt(.04).
        self.assertEqual(intervals(2, .92, "clopper-pearson")[2, 0], .2)

    def test_published_wilson_coefficient(self):
        value = audit(intervals(20, .95, "wilson"), 0., 1.)["infimum"]
        self.assertAlmostEqual(value, .8366, delta=.00015)

    def test_reflection_tail_inversion_and_clipped_lengths(self):
        for n in (1, 7, 32):
            for method in ("wald", "wilson", "clopper-pearson"):
                bounds = intervals(n, .95, method)
                np.testing.assert_allclose(bounds[:,0], 1-bounds[::-1,1], atol=3e-15)
                self.assertTrue(np.all((bounds >= 0) & (bounds <= 1)))
                p = .123
                weights = [math.comb(n,x)*p**x*(1-p)**(n-x) for x in range(n+1)]
                covered = [lo<=p<=hi for lo,hi in bounds]
                cov, width = evaluate(bounds, [p])
                self.assertAlmostEqual(cov[0], sum(w for w,c in zip(weights, covered) if c))
                self.assertAlmostEqual(width[0], sum(w*(hi-lo) for w,(lo,hi) in zip(weights,bounds)))
                if method == "wilson":
                    z = NormalDist().inv_cdf(.975)
                    self.assertEqual(covered,[abs(x-n*p)<=z*math.sqrt(n*p*(1-p)) for x in range(n+1)])
                if method == "clopper-pearson":
                    self.assertAlmostEqual(bounds[0,1], 1-.025**(1/n))
                    self.assertGreaterEqual(audit(bounds, 0, 1)["infimum"], .95-2e-14)
                integral, _ = quad(lambda t: evaluate(bounds, [t])[1][0], 0, 1)
                self.assertAlmostEqual(integral, np.mean(bounds[:,1]-bounds[:,0]))

    def test_restricted_domain_and_nested_grid(self):
        for method in ("wald", "wilson", "clopper-pearson"):
            bounds = intervals(13, .90, method)
            exact = audit(bounds, .073, .81)
            dense, _ = evaluate(bounds, np.linspace(.073, .81, 5001))
            self.assertLessEqual(exact["infimum"], min(dense)+1e-14)
            self.assertLess(min(dense)-exact["infimum"], .005)
            self.assertTrue(.073 <= exact["witness_p"] <= .81)

    def test_boundary_minimum_and_illegal_inputs(self):
        witness = audit(intervals(1,.95,"wilson"), .1, .11)
        self.assertEqual(witness["witness_kind"], "point")
        self.assertAlmostEqual(witness["witness_p"], .11)
        for n, c in [(0,.95), (1,1), (3,float("nan"))]:
            with self.assertRaises(ValueError):
                intervals(n, c, "wilson")
        with self.assertRaises(ValueError):
            audit(intervals(3, .9, "wald"), .95, .05)


if __name__ == "__main__":
    unittest.main()
