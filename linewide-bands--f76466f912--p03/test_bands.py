import csv
from pathlib import Path
import unittest

import numpy as np
from scipy.stats import f

from bands import Design, critical, fit, generate, interval_score, projection, summarize, values_for


class TestBands(unittest.TestCase):
    def test_reference_constants(self):
        c = critical(12,.95)
        for value,target in [(c["t"],2.228138852),(c["WH"],2.864549184),
                             (f.cdf(c["t"]**2/2,2,10),.8667479073)]:
            self.assertAlmostEqual(value,target,8)

    def test_interval_oracle(self):
        rng = np.random.default_rng(72)
        a,b = rng.normal(size=(2,72))
        for lo,hi in [(-3,1.41),(2.1,2.1),(-1000,-1.2)]:
            angles = np.linspace(np.arctan(lo),np.arctan(hi),3001)
            grid = abs(a[:,None]*np.cos(angles)+b[:,None]*np.sin(angles)).max(axis=1)
            exact = interval_score(a,b,lo,hi)
            np.testing.assert_allclose(grid,exact,atol=1e-6)
        self.assertAlmostEqual(interval_score(0,3,-2,2),6/np.sqrt(5))
        self.assertEqual(interval_score(0,0,-2,2),0)

    def test_quadratic_and_affine(self):
        x = np.array([-1,-1,-.3,.5,1,2,5])
        d = Design.build(x)
        e = np.random.default_rng(9).normal(size=(100,len(x)))
        a,b,s = fit(d,e)
        X = np.column_stack([np.ones(len(x)),x])
        coeff = np.linalg.lstsq(X,e.T,rcond=None)[0]
        q = np.sum((X@coeff)**2,axis=0)/s**2
        np.testing.assert_allclose(q,a*a+b*b)
        aa,bb,ss = fit(Design.build(100-4*x),e)
        np.testing.assert_allclose(s,ss)
        np.testing.assert_allclose(interval_score(a,b,-1,2),interval_score(aa,bb,-2,1))

    def test_ordering_and_replay(self):
        d = Design.build(values_for(12,"even"))
        v,y = generate(d,"gaussian",128,250)
        v2,y2 = generate(d,"gaussian",128,250)
        np.testing.assert_array_equal(v,v2)
        np.testing.assert_array_equal(y,y2)
        a,b = v[:,:2].T
        scores = [projection(a,b,0),interval_score(a,b,-.25,.25),
                  interval_score(a,b,-1,1),interval_score(a,b,-4,4),np.hypot(a,b)]
        self.assertTrue(all((u <= w+1e-12).all() for u,w in zip(scores,scores[1:])))
        out = summarize(d,v,.95,"gaussian",0,[("segment",(-1,1))])
        self.assertTrue(all(r["t_only"]==0 for r in out["domains"]))

    def test_bad_input(self):
        for x in ([1,2],[3,3,3],[0,2,np.nan]):
            with self.assertRaises(ValueError): Design.build(x)
        with self.assertRaises(ValueError): interval_score(1,2,1,-2)
        with self.assertRaises(ValueError): critical(12,1)
        with self.assertRaises(ValueError): fit(Design.build([0,1,2]),np.zeros((1,3)))

    def test_frozen_evidence(self):
        dest = Path(__file__).parent/"evidence/v1"
        with (dest/"counts.csv").open() as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows),100)
        grouped = {}
        for row in rows:
            key = tuple(row[k] for k in ("n","layout","law","level","domain"))
            grouped.setdefault(key,[]).append(row)
            self.assertEqual(int(row["WH_hits"])-int(row["t_hits"]),int(row["wh_only"]))
            self.assertEqual(row["t_only"],"0")
        for pair in grouped.values():
            r = pair[0]
            if r["t_exact"]:
                for m in ("t","WH"):
                    hits = sum(int(row[m+"_hits"]) for row in pair)
                    reps = sum(int(row["reps"]) for row in pair)
                    p = float(r[m+"_exact"])
                    self.assertLess(abs(hits/reps-p),5*np.sqrt(p*(1-p)/reps))


if __name__ == "__main__":
    unittest.main()
