"""Independent binomial enumeration plus strict censored endpoint checks."""
import itertools
import math
from fractions import Fraction
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from rkm import staircase, estimate
from rank_interval import rank_interval, ranks


class RankControls(unittest.TestCase):
    def test_minimal_counterexample(self):
        for reading in (.62,.37):
            s=staircase([reading]+[2]*99,[True]+[False]*99)
            fit=estimate(s)
            self.assertEqual(fit['greenwood_diagnostic']['interval'],[reading,reading])
            self.assertEqual(fit['ci95'],[0,2])
            self.assertFalse(fit['population_interval']['upper_closed'])
            self.assertEqual(fit['effective_information']['at_point']['risk'],1)
        self.assertAlmostEqual(1-100*.01*.99**99, .63027036235, places=9)

    def test_analytic_binomial_events(self):
        for n,p in itertools.product([1,8,30,100],[Fraction(1,10),Fraction(1,2),Fraction(9,10)]):
            lo,hi,guarantee=ranks(n,float(p))
            exact=sum(math.comb(n,k)*p**k*(1-p)**(n-k) for k in range(lo,hi))
            self.assertGreaterEqual(exact,Fraction(95,100))
            self.assertAlmostEqual(float(exact),guarantee,places=12)

    def test_compatible_order_enclosure(self):
        rng=np.random.default_rng(410)
        for n in (7,40):
            for p in (.1,.5,.9):
                for rep in range(20):
                    x=rng.integers(0,9,n)
                    lim=rng.integers(0,10,n)
                    seen=x>=lim
                    fit=rank_interval(staircase(np.maximum(x,lim),seen),p,0)
                    lower,upper=fit['ci95']
                    a,b=fit['ranks']
                    if a:
                        self.assertLessEqual(lower,sorted(x)[a-1])
                    if b<=n:
                        exact=sorted(x)[b-1]
                        self.assertTrue(exact<=upper if fit['upper_closed'] else exact<upper)
                    else:
                        self.assertIsNone(upper)

    def test_tied_upper_closed_if_attainable(self):
        s=staircase([1]*100,[True]*90+[False]*10)
        fit=rank_interval(s,.5,0)
        self.assertTrue(fit['upper_closed'])
        self.assertEqual(fit['ci95'],[1,1])
        self.assertEqual(fit['ci_sources'][1],'tied_report_limit_and_detection')


if __name__=='__main__':
    unittest.main(verbosity=2)
