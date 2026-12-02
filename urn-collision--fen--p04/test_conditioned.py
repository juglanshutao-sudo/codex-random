import unittest
from conditioned import conditioned, compare
from urn import Urn

class ConditionalApproximation(unittest.TestCase):
    def test_small_support_and_permutation(self):
        for weights in ([1], [3, 1], [1, 3], [1, 0, 3]):
            model = Urn(weights)
            for n, exact in enumerate(model.exact(5)):
                self.assertAlmostEqual(conditioned(model, n), float(exact))
    def test_conditioning_removes_dominant_hotspot_error(self):
        result = list(compare(Urn([156] + [1] * 364), 60))
        error = max(abs(r['conditional_error']) for r in result)
        self.assertLess(error, 0.01)
        self.assertAlmostEqual(result[7]['baseline_error'], -0.167889, places=5)
