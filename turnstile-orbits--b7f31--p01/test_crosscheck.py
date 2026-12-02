"""Independent propagation and algebraic-census regressions introduced after review."""
from collections import Counter
from itertools import product
from math import gcd, lcm
import unittest

from algebra import census, power
from orbits import CAT, IDENTITY, SHEAR, Setup, observe, orbit_spectrum, permutation
from turnstile import TILTED


class CrossChecks(unittest.TestCase):
    def test_nonorigin_rectangles_by_matrix_power(self):
        for n in range(2,12):
            for matrix in (CAT,SHEAR,TILTED,(-1,0,0,1),(0,1,1,0)):
                cfg = Setup(n,matrix,n,(1,0,1,max(1,n-1)))
                with self.subTest(n=n,matrix=matrix):
                    _, rows = observe(cfg)
                    start = {(1,y) for y in range(n-1)}
                    for t, observed, overlap, _ in rows:
                        a,b,c,d = power(matrix,t,n)
                        cells = {((a*x+b*y)%n,(c*x+d*y)%n) for x,y in start}
                        self.assertEqual(len(cells & start),overlap)
                        counts = [int((x,y) in cells) for y in range(n) for x in range(n)]
                        self.assertEqual(counts,observed)

    def test_exhaustive_small_matrices(self):
        for n in range(2,7):
            for a,b,c,d in product(range(n), repeat=4):
                if gcd(a*d-b*c,n) != 1:
                    continue
                m = (a,b,c,d)
                with self.subTest(n=n,matrix=m):
                    expected = orbit_spectrum(permutation(Setup(n,m,1,(0,0,1,1))))
                    actual = census(n,m)
                    self.assertEqual(actual["spectrum"],expected)
                    for t,count in actual["fixed_points"].items():
                        self.assertEqual(count,sum(k*v for k,v in expected.items() if t%k==0))

    def test_large_shear_closed_form(self):
        # x -> x+y preserves y. Exactly gcd(t,N) rows are fixed by the t-th power.
        n = 1_000_000
        result = census(n,SHEAR)
        self.assertEqual(result["order"],n)
        for t,count in result["fixed_points"].items():
            self.assertEqual(count,n*gcd(t,n))
        self.assertEqual(census(n,IDENTITY)["spectrum"],{1:n*n})

    def test_large_demo_by_products_of_enumerated_cycles(self):
        # A k-cycle times an l-cycle splits into gcd(k,l) cycles of length lcm(k,l).
        combined = {1:1}
        for prime in (3,5,17,257):
            part = orbit_spectrum(permutation(Setup(prime,CAT,1,(0,0,1,1))))
            next_counts = Counter()
            for k,ck in combined.items():
                for length,cl in part.items():
                    next_counts[lcm(k,length)] += ck*cl*gcd(k,length)
            combined = next_counts
        self.assertEqual(census(65535,CAT)["spectrum"],dict(combined))

    def test_unsupported_algebraic_inputs(self):
        for n,matrix in [(8,(2,0,0,1)),(1,CAT),(1_000_001,CAT)]:
            with self.assertRaises(ValueError):
                census(n,matrix)
