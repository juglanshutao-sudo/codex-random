import math
import unittest
from fractions import Fraction as F
from urn import Urn, simulate
from v0 import enumerate_survival


class UrnTests(unittest.TestCase):
    def test_matches_exhaustion_with_zero_and_skew(self):
        weights = [0, 7, 2, 1, 3]
        actual = Urn(weights).exact(6)
        self.assertEqual(actual, [enumerate_survival(weights, n) for n in range(7)])

    def test_classic_365_crossing(self):
        actual = Urn([1] * 365).exact(23)
        for n, prob in enumerate(actual):
            self.assertEqual(prob, F(math.perm(365, n), 365**n))
        self.assertGreater(actual[22], F(1, 2))
        self.assertLess(actual[23], F(1, 2))

    def test_rational_scale_and_permutation(self):
        self.assertEqual(Urn(['0.1', '0.4', '0.4']).exact(4), Urn([4, 4, 1]).exact(4))

    def test_pair_moment_does_not_determine_survival(self):
        a, b = Urn([4,4,1]), Urn([5,2,2])
        self.assertEqual(a.pair, b.pair)
        self.assertEqual(a.poisson(3), b.poisson(3))
        self.assertEqual(b.exact(3)[3] - a.exact(3)[3], F(8, 243))

    def test_no_positive_weights(self):
        for bad in ([], [0,0], [-1,2], ['NaN'], ['inf']):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Urn(bad)

    def test_one_category_and_censoring(self):
        self.assertEqual(simulate(Urn([0, 3]), 4, 10, 19), [0,0,10,0,0,0])
        self.assertEqual(simulate(Urn([1]), 1, 10, 19), [0,0,10])
        self.assertEqual(simulate(Urn([1]), 0, 10, 19), [0,10])

    def test_simulation_repeatability_and_conservation(self):
        u = Urn([1,2,6])
        h = simulate(u, 3, 1000, 19)
        self.assertEqual(h, simulate(u, 3, 1000, 19))
        self.assertEqual(sum(h), 1000)
        self.assertTrue(h[2] > h[3] > h[4] > 0)
