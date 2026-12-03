import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

from decisions import cost_summary, describe, explain, flip_cost, oracle_cost
from shrinkage import GRID, data_seed, draw, population
from study import do_run


class DecisionChecks(unittest.TestCase):
    def test_exact_ties_strict_reversal_and_infinite_prediction(self):
        fa=np.array([.2,.2,.4,.2,.2])
        fb=np.array([.6,.2,.2,.6,.6])
        sa=np.array([.8,1,.7,np.inf,np.inf])
        sb=np.array([.3,2,.1,.3,np.inf])
        resolved, flip, f, s = flip_cost(fa,fb,sa,sb)
        np.testing.assert_array_equal(resolved,[1,1,1,1,0])
        np.testing.assert_array_equal(flip,[1,0,0,1,0])
        np.testing.assert_allclose(f,[.4,0,0,.4,0])
        np.testing.assert_allclose(s,[.5,0,0,np.inf,0])
        for first, second in zip((resolved,flip,f,s),flip_cost(fb,fa,sb,sa)):
            np.testing.assert_array_equal(first,second)
        self.assertEqual(cost_summary(s[flip])[:5],[2,1,np.inf,None,None])
        self.assertEqual(cost_summary(np.array([]))[:3],[0,0,None])
        self.assertEqual(cost_summary(f,report_interval=False)[3:5],[None,None])

    def test_grid_oracle_and_direct_case(self):
        c=population(5,"geometric")
        x=draw(data_seed(376,"gaussian","geometric",5,19,0),19,np.linalg.cholesky(c),"gaussian")
        s=x.T@x/19
        estimators=(1-GRID[:,None,None])*s+GRID[:,None,None]*s.trace()/5*np.eye(5)
        f=((estimators-c)**2).sum(axis=(1,2))/(c**2).sum()
        sc=(np.linalg.slogdet(estimators)[1]-np.linalg.slogdet(c)[1]+
            np.trace(np.linalg.solve(estimators,c),axis1=1,axis2=2)-5)/10
        with tempfile.TemporaryDirectory() as name,patch("study.plot"):
            out=Path(name)
            do_run(out,[("gaussian","geometric",5,19,.26)],3,376)
            row=explain(out,"gaussian","geometric",5,19,0,"CV","OAS")
            self.assertAlmostEqual(row["grid_matrix_cost"],f[sc.argmin()]-f.min(),12)
            self.assertAlmostEqual(row["grid_score_cost_nat_per_dim"],sc[f.argmin()]-sc.min(),12)
            with self.assertRaisesRegex(ValueError,"repeat"):
                explain(out,"gaussian","geometric",5,19,3,"CV","OAS")

    def test_t6_matrix_interval_omitted_in_all_exports(self):
        with tempfile.TemporaryDirectory() as root, patch("study.plot"), patch("decisions.plot"):
            folder = Path(root)
            cells = [(law, "spike", 5, 19, 5/19) for law in ("gaussian","t6")]
            do_run(folder,cells,40,376)
            describe(folder,folder)
            for filename in ("grid_cost.csv","pair_cost.csv"):
                with (folder/filename).open() as handle:
                    rows = list(csv.DictReader(handle))
                for row in rows:
                    if int(row["datasets"]) < 2:
                        continue
                    bounds = [row["mean_low"],row["mean_high"]]
                    t6_matrix = row["law"]=="t6" and row["cost"].startswith("matrix")
                    self.assertEqual(bounds==["",""],t6_matrix)
                    self.assertTrue(all(row[k] for k in ("mean","median","q90")))
                self.assertTrue(any(r["law"]=="t6" and r["cost"].startswith("matrix")
                                    and int(r["datasets"])>1 and float(r["mean"])>0 for r in rows))

    def test_grid_preserves_infinite_cost(self):
        _,_,f,s=oracle_cost(np.array([[0.,2.],[1.,2.]]),np.array([[np.inf,.2],[.3,.1]]))
        np.testing.assert_array_equal(f,[2.,1.])
        np.testing.assert_allclose(s,[np.inf,.2])
