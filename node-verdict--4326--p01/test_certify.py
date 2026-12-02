import unittest
from fractions import Fraction as F
from math import prod

from certify import controls, bisect, enclosure


class ContinuousBounds(unittest.TestCase):
    def test_quadratic_exact_maximum(self):
        low, high, x, _ = enclosure(2)
        self.assertEqual(low, F(5, 4))
        self.assertLessEqual(high - low, F(1, 10**6))
        self.assertEqual(abs(x), F(1, 2))

    def test_midpoints_agree_with_independent_cardinals(self):
        for degree in (3, 7, 12):
            for k in range(degree):
                x = F(2*k + 1, 2)
                direct = sum(abs(prod((x-i)/(j-i) for i in range(degree+1) if i != j))
                             for j in range(degree+1))
                left, right = bisect(controls(degree, k))
                self.assertEqual(left[-1], direct)
                self.assertEqual(right[0], direct)
