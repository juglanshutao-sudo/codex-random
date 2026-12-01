import unittest
from study import classify, interval

class DecisionTests(unittest.TestCase):
    def test_intervals_measure_uncertainty_of_mean(self):
        mean, lo, hi = interval([1.0, 3.0, 2.0])
        self.assertEqual(mean, 2)
        self.assertAlmostEqual(hi - mean, 2.497705474412374 / (3 ** 0.5))
        self.assertAlmostEqual(mean - lo, hi - mean)

    def test_boundaries_do_not_sneak_through(self):
        self.assertEqual(classify(-.009, .009, -.01, .01), "supported")
        self.assertEqual(classify(-.01, .01, -.01, .01), "inconclusive")
        self.assertEqual(classify(.011, .012, -.01, .01), "contradicted")
        self.assertEqual(classify(.03, .039, .04, None), "contradicted")
        self.assertEqual(classify(.041, .06, .04, None), "supported")
