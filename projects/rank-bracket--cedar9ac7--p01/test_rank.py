import unittest
import numpy as np
from rank import fit, components, pair_credit, read_league

class ModelTests(unittest.TestCase):
    def test_two_players_plus_isolate(self):
        wins = np.array([[0, 3, 0], [0, 0, 0], [0, 0, 0]])
        score, rate = fit(wins, 1)
        np.testing.assert_allclose(score, [.6462698010514261,-.6462698010514261,0], atol=1e-8)
        np.testing.assert_allclose(rate, [.8,.2,.5])
        self.assertEqual(components(wins).tolist(), [0,0,1])

    def test_no_edges_tie(self):
        score, _ = fit(np.zeros((4,4)), 1)
        self.assertEqual(pair_credit(np.arange(4),score).mean(), 0.5)

    def test_invalid_inputs(self):
        for obj in [{}, {"players":["a","a"],"series":[]},
                    {"players":["a","b"],"series":[["a","b",-1]]},
                    {"players":["a","b"],"series":[["a","c",1]]},
                    {"players":["a","b"],"series":[["a","a",1]]}]:
            with self.assertRaises(ValueError):
                read_league(obj)

    def test_records_aggregate(self):
        _, w = read_league({"players":["b","a","c"],"series":[["a","b",2],["a","b",1]]})
        self.assertEqual(w[1,0],3)
        self.assertEqual(w.sum(),3)

class HighCountStress(unittest.TestCase):
    def test_decisive_series_and_chain(self):
        for n in (2,4,16):
            w = np.zeros((n,n),dtype=int)
            w[np.arange(n-1),np.arange(1,n)] = 10**6
            for lam in (1e-6,.1,1):
                with self.subTest(n=n,lam=lam):
                    score,_ = fit(w,lam)
                    self.assertTrue(np.all(np.diff(score)<0))
                    self.assertAlmostEqual(score.sum(),0,places=7)
    def test_decisive_star(self):
        w = np.zeros((16,16),dtype=int)
        w[0,1:] = 10**6
        score,_ = fit(w,1)
        np.testing.assert_allclose(score[1:],score[1],atol=1e-8)
        self.assertAlmostEqual(score.sum(),0,places=7)

class OffsetTest(unittest.TestCase):
    def test_known_equivalence_classes(self):
        from offset_witness import audit
        data = {"players":["a","b","c"],"series":[["a","b",3]]}
        report = audit(data,[1,-1,0])
        self.assertEqual(len(report["cases"]),5)
        self.assertEqual([r["across_accuracy"] for r in report["cases"]], [.5,.75,1,.75,.5])
        self.assertEqual([r["minimum_offset_inclusive"] for r in report["cases"]],[False,True,False,True,False])
        self.assertTrue(all(r["max_observed_probability_change"] == 0 for r in report["cases"]))

class OptimizerOracle(unittest.TestCase):
    def test_signed_logistic_objective(self):
        from scipy.optimize import minimize
        from scipy.special import expit
        # Expand counts into observations as an independent representation.
        rows = [(0,1)]*3 + [(1,0)] + [(1,2)]*4 + [(0,2)] + [(2,3)]*2
        design = np.eye(5)[[a for a,b in rows]] - np.eye(5)[[b for a,b in rows]]
        w = np.zeros((5,5))
        for a,b in rows:
            w[a,b] += 1
        for lam in (.1,1,10):
            fun = lambda s: np.logaddexp(0,-design @ s).sum()+lam*(s @ s)/2
            jac = lambda s: -design.T @ expit(-design @ s)+lam*s
            ref = minimize(fun,np.zeros(5),jac=jac,method="BFGS",options={"gtol":1e-9})
            np.testing.assert_allclose(fit(w,lam)[0],ref.x,atol=1e-7)
            s = np.linspace(-.5,.5,5)
            for j,u in enumerate(np.eye(5)*1e-6):
                self.assertAlmostEqual((fun(s+u)-fun(s-u))/2e-6,jac(s)[j],places=7)
