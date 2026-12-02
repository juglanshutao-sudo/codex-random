"""Algorithm invariants and an independent order-CDF integral for the ordinary median."""
import csv
import gzip
import math
import unittest
from fractions import Fraction as F
from math import comb
from pathlib import Path

from furnace import conditional_terms, estimates, hd_weights, median_weights, risk, worst_percent

HERE = Path(__file__).resolve().parent


def median_reference(n, epsilon, amp):
    """For x>=0, P(M>x)=P(Bin(n,P(X>x))>=half); integrate 4*x*P(M>x)."""
    half = (n+1)//2
    # At 0 <= x < 1, P(X>x)=(1-(1-epsilon)*x)/2.
    # Expand q^j(1-q)^(n-j) before integrating each monomial.
    central = F(0)
    for j in range(half,n+1):
        for a in range(j+1):
            for b in range(n-j+1):
                central += (F(4*comb(n,j)*comb(j,a)*comb(n-j,b)*(-1)**a,
                              2**n * (a+b+2)) * (1-epsilon)**(a+b))
    q = epsilon/2
    beyond_one = sum(comb(n,j)*q**j*(1-q)**(n-j) for j in range(half,n+1))
    return central+2*(amp*amp-1)*beyond_one


class FurnaceChecks(unittest.TestCase):
    def test_weights_against_integrated_polynomial(self):
        for n in (1,3,5,11,21):
            w = hd_weights(n)
            self.assertEqual(sum(w),1)
            self.assertEqual(w,w[::-1])
            a = (n+1)//2
            def integral(x):
                return sum(F((-1)**k*comb(a-1,k),a+k)*x**(a+k) for k in range(a))
            norm = integral(F(1))
            self.assertEqual(w,tuple((integral(F(i+1,n))-integral(F(i,n)))/norm for i in range(n)))
        for n in (0,2,-1):
            with self.assertRaises(ValueError):
                hd_weights(n)

    def test_conditional_cases(self):
        self.assertEqual(conditional_terms(hd_weights(1),0,0),(0,0,F(1,3)))
        self.assertEqual(conditional_terms(hd_weights(5),0,5),(1,0,0))
        self.assertEqual(conditional_terms(median_weights(5),3,0),(-1,0,0))
        for n in (1,5,11):
            for e,a in ((F(0),1),(F(1,100),30),(F(1,20),300)):
                self.assertEqual(risk(median_weights(n),e,a),median_reference(n,e,a))
        self.assertEqual(risk(hd_weights(1),F(1,20),30),F(19,60)+45)

    def test_pair_and_fractional_tail(self):
        w = tuple(map(float,hd_weights(5)))
        self.assertEqual(estimates([0,0,0,0,100],w),(0,5.792))
        self.assertEqual(worst_percent(range(150)),(149+0.5*148)/1.5)
        self.assertEqual(worst_percent([-10,1,4]),10)

    def test_frozen_evidence(self):
        with gzip.open(HERE/'evidence/trials.csv.gz','rt') as fp:
            rows = csv.DictReader(fp)
            count = sum(1 for _ in rows)
        self.assertEqual(count, 3*5*16*512)
        with (HERE/'evidence/cells.csv').open() as fp:
            rows = list(csv.DictReader(fp))
        self.assertEqual(len(rows),15)
        for row in rows:
            self.assertEqual(F(row['exact_mse_hd'])-F(row['exact_mse_median']),F(row['exact_delta']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
