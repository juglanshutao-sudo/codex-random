import unittest

from forms import reduce_form


class ReductionTests(unittest.TestCase):
    def test_boundary_and_proper_orientation(self):
        cases = [
            ((1, 2, 3), (1, 0, 2)),
            ((2, -2, 3), (2, 2, 3)),
            ((3, -1, 3), (3, 1, 3)),
            ((2, -1, 3), (2, -1, 3)),
            ((2, 1, 3), (2, 1, 3)),
            ((2, 4, 6), (2, 0, 4)),
        ]
        for original, expected in cases:
            with self.subTest(original=original):
                result, matrix = reduce_form(original)
                self.assertEqual(result, expected)
                (p, q), (r, s) = matrix
                self.assertEqual(p * s - q * r, 1)
                a, b, c = original
                def evaluate(x, y):
                    return a*x*x + b*x*y + c*y*y
                aa, cc = evaluate(p, r), evaluate(q, s)
                self.assertEqual((aa, evaluate(p+q, r+s)-aa-cc, cc), result)


class CensusTests(unittest.TestCase):
    def test_independent_scan_all_negative_discriminants_to_512(self):
        from collections import defaultdict
        from math import gcd
        from forms import classes
        observed = defaultdict(list)
        # Independent lattice scan over (a,b,c), without computing c by division.
        for a in range(1, 14):
            for b in range(-a, a+1):
                for c in range(a, 130):
                    d = b*b-4*a*c
                    if -512 <= d < 0 and gcd(a,b,c) == 1:
                        if (abs(b) == a or a == c) and b < 0:
                            continue
                        observed[d].append((a,b,c))
        for d in range(-512, 0):
            if d % 4 in (0, 1):
                self.assertEqual(classes(d), observed[d], d)
