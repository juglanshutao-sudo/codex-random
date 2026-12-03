import unittest
import numpy as np

from shrinkage import GRID, analytic_weights, cv_scores, draw, evaluate, fit_sample, population, risk
from study import ordered, wilson
from controls import dense_cv
from sklearn.covariance import ledoit_wolf, oas


class StudyChecks(unittest.TestCase):
    def test_diagonal_and_exact_truth(self):
        diag=np.array([.2,1.,3.,4.])
        x=np.diag(np.sqrt(len(diag)*diag))
        cov=np.diag([.8,1.2,1.8,5.])
        f,s=risk(fit_sample(x),GRID,cov)
        for i,a in enumerate(GRID):
            v=(1-a)*diag+a*diag.mean()
            self.assertAlmostEqual(f[i],np.sum((v-cov.diagonal())**2)/np.sum(cov**2),12)
            self.assertAlmostEqual(s[i],np.mean(np.log(v/cov.diagonal())+cov.diagonal()/v-1)/2,12)
        f,s=risk(fit_sample(x),[0.],np.diag(diag))
        np.testing.assert_allclose([f,s],0,atol=1e-14)

    def test_singular(self):
        x=np.random.default_rng(23).normal(size=(4,7))
        model=fit_sample(x)
        self.assertEqual(model.alpha0,"structural")
        f,s=risk(model,GRID,np.eye(7))
        self.assertTrue(np.isinf(s[0]))
        self.assertTrue(np.isfinite(s[1:]).all() and np.isfinite(f).all())
        self.assertTrue(np.isinf(cv_scores(x)[0]))
        self.assertEqual(fit_sample(np.ones((7,4))).alpha0,"numerical")
        self.assertEqual(fit_sample(np.eye(4)).alpha0,"ok")

    def test_fold_weighting_and_leakage(self):
        x=np.random.default_rng(16).normal(size=(23,5))*[.5,1.,2.,4.,8.]
        np.testing.assert_allclose(cv_scores(x),dense_cv(x),atol=1e-12)
        a=evaluate(x,np.eye(5))[0]
        b=evaluate(x,population(5,"geometric"))[0]
        np.testing.assert_array_equal(a,b)
        self.assertEqual(a[-1],GRID[np.argmin(dense_cv(x))])

    def test_baselines(self):
        for n,p in ((16,6),(7,14),(30,30)):
            x=np.random.default_rng(n).normal(size=(n,p))*np.linspace(.3,2.,p)
            w=analytic_weights(x,fit_sample(x))
            refs=[method(x,assume_centered=True)[1] for method in (ledoit_wolf,oas)]
            np.testing.assert_allclose(w,refs,rtol=1e-12)

    def test_invariant_coordinates_and_units(self):
        x=np.random.default_rng(92).normal(size=(22,8))
        q,_=np.linalg.qr(x[:8])
        c=population(8,"block")
        a=evaluate(x,c)
        b=evaluate(3*x@q,9*q.T@c@q)
        for j in range(5):
            np.testing.assert_allclose(a[j],b[j],atol=1e-12)

    def test_bad_inputs_and_rank_ties(self):
        for x in (np.zeros((2,3)),np.array([[np.nan]])):
            with self.assertRaises(ValueError):
                fit_sample(x)
        with self.assertRaises(ValueError):
            cv_scores(np.ones((2,2)))
        with self.assertRaises(ValueError):
            fit_sample(np.eye(3)).path([-.1])
        with self.assertRaises(ValueError):
            draw(np.random.default_rng(10),5,np.eye(2),"t2")
        self.assertEqual(ordered(np.array([np.inf]),np.array([np.inf]))[0],0)
        self.assertGreater(wilson(0,100)[1],0)


if __name__=="__main__":
    unittest.main()
