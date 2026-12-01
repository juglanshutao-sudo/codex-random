import unittest

from decompose import variance_budget


class DecompositionTests(unittest.TestCase):
    def test_single_site_has_no_order_uncertainty(self):
        # All permutations cross at 1; conditioning eliminates all variance.
        result = variance_budget([0, 2], [.25, .75], 14)
        for point in result["points"]:
            self.assertEqual(point["conditioned"], 0)
            self.assertAlmostEqual(point["shared_indicator"], .25*.75/14)
            self.assertAlmostEqual(point["split_indicator"], .25*.75/7)

    def test_two_by_two_order_variance_agrees_with_enumeration(self):
        # Four of six two-site configurations do not cross.
        result = variance_budget([0, 0, 8, 16, 0], [.5], 56)["points"][0]
        values = [11/16]*8 + [5/16]*16
        mean = sum(values)/len(values)
        expected = sum((x-mean)**2 for x in values)/len(values)/56
        self.assertAlmostEqual(result["conditioned"], expected)
        self.assertAlmostEqual(result["shared_indicator"] - result["conditioned"],
                               result["integrated_out"])
