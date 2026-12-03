import unittest
import numpy as np
from transport import Clouds, METHODS, exact, make_clouds, reference, rounded, residual, solve
from report import derive


class TransportTests(unittest.TestCase):
    def test_translation_and_identity(self):
        for d in (1, 2):
            for family, expected in [('identity',0),('translation',2.25)]:
                cloud = make_clouds(family,d,83)
                self.assertAlmostEqual(exact(cloud,cloud.costs()[0][0]),expected,places=9)

    def test_analytic_entropic_solution(self):
        c = np.array([[0.,1.],[1.,0.]])
        a = np.full(2,.5)
        for method in METHODS:
            e = .2
            z = solve(c,a,a,e,32,method)
            self.assertEqual(z['passes'],66)
            self.assertAlmostEqual(z['feasible_linear'],1/(1+np.exp(1/e)),places=11)
            self.assertAlmostEqual(z['primal'],-e*np.log((1+np.exp(-1/e))/2),places=11)
            self.assertAlmostEqual(z['gap'],0,places=12)

    def test_infeasible_iterate(self):
        c = np.array([[0.,1.],[1.,0.]])
        a,b = np.array([.9,.1]),np.array([.1,.9])
        z = solve(c,a,b,.01,8,'log')
        self.assertLess(z['raw_linear'],1e-10)
        self.assertGreater(z['marginal_l1'],1.5)
        self.assertGreaterEqual(z['feasible_linear'],.8-1e-12)
        r = reference(c,a,b,.01)
        self.assertTrue(r['ref_certified'])
        self.assertLessEqual(z['dual'],r['ref_primal']+1e-12)
        self.assertGreaterEqual(z['primal'],r['ref_dual']-1e-12)

    def test_round_zero_and_rectangular(self):
        a,b = np.array([.9,.1]),np.array([.2,.3,.5])
        p = rounded(np.zeros((2,3)),a,b)
        self.assertTrue(np.allclose(p,np.outer(a,b)))
        self.assertLess(residual(p,a,b),1e-15)
        for d in (1,2):
            cloud = Clouds(np.zeros((2,d)),a,np.ones((3,d)),b)
            self.assertAlmostEqual(exact(cloud,cloud.costs()[0][0]),d)

    def test_scale_zero_and_invalid(self):
        a = [1.]
        cloud = Clouds([[0.]],a,[[0.]],a)
        self.assertEqual(cloud.costs()[1],1.)
        for bad in ([[float('nan')]],[],[[1.,2.,3.]]):
            with self.assertRaises(ValueError):
                Clouds(bad,a,[[0.]],a)
        for bad in ([0.],[.1],[1.,1.]):
            with self.assertRaises(ValueError):
                Clouds([[1.]],bad,[[0.]],a)

    def test_underflow(self):
        c = np.ones((2,2))
        a = np.full(2,.5)
        z = solve(c,a,a,.001,8,'kernel')
        self.assertEqual((z['status'],z['zeros']),('nonfinite',4))
        self.assertAlmostEqual(solve(c,a,a,.001,8,'log')['feasible_linear'],1.)

    def test_close_masses_lp(self):
        xy = [[0., 0.], [1., 0.]]
        for delta in (8e-11, -8e-11):
            cloud = Clouds(xy,[.5+delta,.5-delta],xy,[.5,.5])
            expected = abs(cloud.a[0] - .5)
            self.assertAlmostEqual(exact(cloud, cloud.costs()[0][0]),expected,delta=2e-16)

    def test_common_physical_start(self):
        z = make_clouds('unequal',2,29)
        costs, scale = z.costs()
        cold = [solve(costs[0]/scale,z.a,z.b,.01,32,m) for m in ('kernel','log')]
        self.assertEqual(cold[0]['zeros'],0)
        for key in ('raw_linear','feasible_linear','marginal_l1','primal','dual'):
            self.assertAlmostEqual(cold[0][key],cold[1][key],places=12)

    def test_divergence_interval(self):
        from run import rows
        cloud = make_clouds('translation',2,11,8)
        triple = {r['term']:r for r in rows('translation',2,11,cloud,[.05],[32],['log'])}
        r = derive(triple)
        self.assertLessEqual(r['s_lo'],2.25+1e-11)
        self.assertGreaterEqual(r['s_hi'],2.25-1e-11)
        self.assertEqual(r['all_entry_visits'],3*8*8*66)


if __name__ == '__main__':
    unittest.main()
