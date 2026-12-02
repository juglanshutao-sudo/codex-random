from fractions import Fraction as F
from itertools import product
import unittest
from box import envelope, stress
from delta import exact_fold


class EnvelopeTests(unittest.TestCase):
    def test_interior_and_extrema_exact(self):
        for triple in product(map(F, (-2, 0, 3)), repeat=3):
            r = F(1, 8)
            result = envelope(triple, r)
            if abs(triple[0] - 2*triple[1] + triple[2]) <= 4*r:
                self.assertEqual(result["status"], "contains_singular_window")
                continue
            low, high = result["minimum"], result["maximum"]
            self.assertEqual(exact_fold(*result["minimum_at"]), low)
            self.assertEqual(exact_fold(*result["maximum_at"]), high)
            for differences in product((-r, -r/3, 0, r/2, r), repeat=3):
                value = exact_fold(*(x+y for x,y in zip(triple, differences)))
                self.assertLessEqual(low, value)
                self.assertLessEqual(value, high)

    def test_report_and_singular_boundary(self):
        report = stress((F(1), F(3,2), F(7,4)), F(1,32))
        self.assertEqual(report["observed_max_shift"], F(9,16))
        self.assertEqual(report["certified_bound"], F(25,16))
        self.assertEqual(envelope((F(0), F(1), F(3)), F(1,4))["status"],
                         "contains_singular_window")
