import unittest
import numpy as np
from thermal import signal, jacobian, schedules, objective, Profile


class ThermalTests(unittest.TestCase):
    def test_equal_modes(self):
        t = np.geomspace(.05, 20, 13)
        np.testing.assert_allclose(signal(t, 2, 2, .1), signal(t, 2, 2, .9))
        self.assertLess(np.linalg.matrix_rank(jacobian(t, 2, 2, .4)), 3)

    def test_jacobian(self):
        t = np.geomspace(.05, 20, 13)
        p = np.array([np.log(.8), np.log(4.5), .4]); h = 1e-6
        def evaluate(p):
            return signal(t, np.exp(p[0]), np.exp(p[1]), p[2])
        d = np.stack([(evaluate(p+h*v)-evaluate(p-h*v))/(2*h) for v in np.eye(3)],axis=1)
        np.testing.assert_allclose(d, jacobian(t,.8,4.5,.4), atol=1e-9)

    def test_fair_design(self):
        opts = schedules(12, [(.8, 4., .5),(1.1, 6., .3)])
        for times in opts.values():
            self.assertEqual(len(np.unique(times)), 12)
            self.assertTrue(np.all(np.diff(times)>0))
        self.assertLessEqual(objective(opts['fisher'],[(.8,4.,.5),(1.1,6.,.3)]),objective(opts['log'],[(.8,4.,.5),(1.1,6.,.3)])+1e-7)

    def test_exact_pair(self):
        t = np.geomspace(.05, 20, 15)
        result = Profile(t).estimate(signal(t,.94,4.51,.42),.01)
        np.testing.assert_allclose([result['fast'],result['slow'],result['weight']],[.94,4.51,.42],atol=1e-5)

if __name__=='__main__': unittest.main()
