import csv
import gzip
import json
import math
from pathlib import Path
import unittest

import numpy as np
from scipy.integrate import quad
from scipy.stats import norm

from report import interval, summarize
from study import Cell, density_logs, diagnostics, grid, raw_and_clip, trial, truths


class ExperimentTests(unittest.TestCase):
    def test_truth_and_proposal_normalization(self):
        for cell in (grid()[0], grid()[46], grid()[-1]):
            p = lambda x: (1-cell.p)*norm.pdf(x) + cell.p*norm.pdf(x-cell.d)
            ref = (quad(p,cell.d/2,np.inf)[0],
                   quad(lambda x: (.5+.5*math.cos(2*math.pi*x/cell.d))*p(x),-30,40)[0])
            np.testing.assert_allclose(ref,truths(cell),atol=2e-10)
            for f in (0, .05, 1):
                explicit = lambda x: ((1-f)*((1-cell.q)*norm.pdf(x,cell.mu,cell.sd) +
                                              cell.q*norm.pdf(x,cell.d,1)) +
                                      f*norm.pdf(x,cell.d/2,max(2,math.hypot(1,cell.d/2))))
                x=np.linspace(-8,16,51)
                lp,lq=density_logs(x,cell,f)
                np.testing.assert_allclose(np.exp(lp),p(x))
                np.testing.assert_allclose(np.exp(lq),explicit(x))
                self.assertAlmostEqual(quad(lambda x: math.exp(density_logs(x,cell,f)[1]),-50,60)[0],1)

    def test_clipping_and_shift_invariance(self):
        v=np.array([1.,1.,1.,97.])
        w,t=raw_and_clip(np.log(v)+300)
        np.testing.assert_allclose(w,v/100)
        np.testing.assert_allclose(t,np.array([1.,1.,1.,50.])/53)

    def test_equal_weights_and_tail_ties(self):
        for v in (np.full(256,11.), np.r_[np.zeros(254),1.,2.]):
            weights,_,k,status=diagnostics(v)
            self.assertTrue(np.isnan(k))
            self.assertEqual(status,"indeterminate")
            np.testing.assert_allclose(weights[0],weights[2])

    def test_paired_reproducibility_and_edge_mixtures(self):
        for q in (0.,1.):
            c=Cell(7,"custom",5,.25,q,256)
            a,b,d=trial(c,3,221,0)
            self.assertEqual({**a,"arm":"defense"},b)
            self.assertEqual(a["latent"],int(256*q))
            self.assertEqual([a,b,d],trial(c,3,221,0))
            b1=trial(c,3,221,1)[1]
            self.assertEqual((b1["broad"],b1["latent"]),(256,0))

    def test_invalid_inputs(self):
        for d,p,q,n in [(0,.5,.5,256),(1,np.nan,.1,256),(1,.5,1.1,256),(1,.5,.5,8)]:
            with self.assertRaises(ValueError): Cell(0,"bad",d,p,q,n)

    def test_aggregates(self):
        cell=grid()[46]
        rows=[r for i in range(5) for r in trial(cell,i,20261202,0)]
        summary,pairs=summarize([cell],rows,0)
        self.assertTrue(all(x["base_minus_defense"]==0 and x["lo"]<=0<=x["hi"] for x in pairs))
        for r in summary:
            if r["arm"]=="direct": continue
            self.assertEqual(sum(r[k+"_num"] for k in ("pass","warn","indeterminate")),5)
            self.assertLessEqual(r["silent_num"],min(r["pass_num"],r["bad_num"]))
        self.assertEqual(interval(0,0),(None,None))

    def test_archived_reference_psis(self):
        reference=json.loads(Path("evidence/psis-reference.json").read_text())
        for case in reference["cases"]:
            logw=np.random.default_rng(case["seed"]).normal(size=case["n"]) * case["scale"]
            weights,_,k,_=diagnostics(logw)
            self.assertAlmostEqual(k,case["k"],places=11)
            np.testing.assert_allclose(weights[2][::13],case["every_13th_weight"],rtol=1e-11,atol=1e-14)

    def test_archive_shape_and_primary_replay(self):
        with gzip.open("results/study/trials.csv.gz","rt") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),57*100*3)
        self.assertEqual(len({(r["cell"],r["rep"],r["arm"]) for r in rows}),len(rows))
        c=grid()[46]
        actual=trial(c,13,20261202)
        stored=[r for r in rows if r["cell"]=="46" and r["rep"]=="13"]
        for a,b in zip(actual,stored,strict=True):
            self.assertEqual(a["arm"],b["arm"])
            self.assertEqual(a["status"],b["status"])
            self.assertAlmostEqual(a["raw_region"],float(b["raw_region"]),places=12)


if __name__=="__main__":
    unittest.main()
