"""Boundary controls and an independent exact enumeration of small completions."""
import csv
import itertools
from fractions import Fraction
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from analyze import load
from rkm import staircase, estimate, completion, greenwood_diagnostic
from study import generate, limits_for, truth


class Controls(unittest.TestCase):
    def test_no_censoring_exact_empirical_inverse(self):
        for n in (1,7,30,100,300):
            x = np.random.default_rng(n).integers(1,50,n)
            s = staircase(x,np.ones(n,bool))
            for p in (.01,.1,.25,.5,.9,.99):
                self.assertEqual(estimate(s,p)['point'],np.quantile(x,p,method='inverted_cdf'))

    def test_ties_risk_and_probability_mass(self):
        s=staircase([1,1,2],[False,True,True])
        np.testing.assert_array_equal(s.risk,[3,2])
        np.testing.assert_allclose(s.f_left,[2/3,1/3])
        self.assertIsNone(estimate(s,1/3)['point'])
        self.assertEqual(estimate(s,.5)['point'],1)
        self.assertEqual(estimate(s,.8)['point'],2)
        self.assertAlmostEqual(sum(s.f-s.f_left)+s.f_left[-1],1)

    def test_all_undetected_and_small_sample_extremes(self):
        s=staircase([2]*100,[False]*100)
        fit=estimate(s)
        self.assertEqual((fit['point'],fit['point_bounds'],fit['ci95']),(None,[0,2],[0,2]))
        self.assertEqual(fit['ci_sources'],['completion_floor','strict_reporting_limit'])
        fit=estimate(staircase([2],[True]),p=.5)
        self.assertEqual(fit['ci_type'],'both_open')
        self.assertEqual(fit['ci95'],[0,None])

    def test_finite_sample_sharp_bounds(self):
        x=np.array([1.,2.,2.,3.])
        for d in itertools.product([True,False], repeat=len(x)):
            d=np.array(d)
            # Grid includes values arbitrarily close to every strict limit.
            choices=[[v] if exact else [0.,v-1e-7] for v,exact in zip(x,d)]
            for p in (.25,.5,.75):
                qs=[np.quantile(y,p,method='inverted_cdf') for y in itertools.product(*choices)]
                report=completion(x,d,p,0)
                self.assertEqual(report['bounds'][0],min(qs))
                self.assertAlmostEqual(report['bounds'][1],max(qs),places=6)
                self.assertEqual(report['upper_attained'],max(qs)==report['bounds'][1])

    def test_report_bounds_with_nonzero_floor(self):
        s=staircase([2,2],[False,False])
        self.assertEqual(estimate(s,.1,1.)['point_bounds'],[1.,2.])

    def test_threshold_and_schema_validation(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'file.csv'
            for row in ("x,A,1,2,detect","x,A,1,2,lt","x,A,0,0,lt","x,A,nan,1,lt",
                        "x,A,1,1,missing","x,,1,1,detect","x,A,1,1,detect\nx,A,2,1,detect"):
                path.write_text("id,batch,value,limit,status\n"+row+"\n")
                with self.assertRaises(ValueError):
                    load(path,0)

    def test_first_miss_replays_from_seed(self):
        import json
        meta=json.loads((ROOT/'evidence/study/first_miss.json').read_text())
        x,u=generate(meta['seed'],meta['law'],meta['n'],meta['rep'],.7)
        limits=limits_for(meta['mode'],x,u,[.25,1.1],[.22,.7,1.35],1)
        s=staircase(np.maximum(x,limits),x>=limits)
        self.assertEqual(greenwood_diagnostic(s)['ci95'],meta['results']['reverse_KM'][1:3])
        self.assertLess(greenwood_diagnostic(s)['ci95'][1],truth('lognormal',.1,.7))

    def test_published_june_sample(self):
        rows=load(ROOT/'demo/atrazine-june.csv',0)
        self.assertEqual(len(rows),24)
        self.assertEqual(sum(r['status']=='lt' for r in rows),9)
        self.assertEqual({r['limit'] for r in rows},{.01})


if __name__=='__main__':
    unittest.main(verbosity=2)
