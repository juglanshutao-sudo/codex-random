import unittest
from fractions import Fraction
from moments import analyze


class ShiftedVarianceTests(unittest.TestCase):
    def test_distinct_stored_values_one_ulp_apart(self):
        for k in (52,53):
            base, spacing = 2**k, 2**(k-52)
            pair = list(map(Fraction, (base,base+spacing)))
            for values in (pair, pair[::-1]):
                for chunk in (1, 2):
                    r = analyze(values, chunk=chunk, shifted=True)
                    self.assertEqual(r['methods']['shifted_corrected']['absolute_exact'], '0')
                    self.assertEqual(r['reference_exact'], str(Fraction(spacing**2,2)))
