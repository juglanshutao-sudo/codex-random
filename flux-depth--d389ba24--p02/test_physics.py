import unittest
import numpy as np
from physics import DT, DEPTHS, N, Inversion, simulate, observation_matrix, step_response


class PhysicsTests(unittest.TestCase):
    def test_bison_case_six(self):
        # Use the original internally consistent inch-based units, ECAR 131 table 8.
        k=.45
        alpha=k/(4.2e5*2.7e-5)
        for depth,expected in ((0,94.593),(1,80.764)):
            actual=60+7.3*step_response([90], depth, k, alpha)[0]
            self.assertAlmostEqual(expected,actual,places=3)

    def test_discretization(self):
        exact=np.array([4000*step_response(np.arange(1,N+1)*DT,d) for d in DEPTHS])
        errors=[]
        for dx,steps in ((.0005,8),(.00025,16),(.000125,32)):
            _,y=simulate("constant",dx=dx,substeps=steps)
            errors.append(np.max(abs(y-exact)))
        print("constant-source maximum errors (K)",errors)
        self.assertTrue(errors[0]>errors[1]>errors[2])
        self.assertLess(errors[1],.01)

    def test_source_causality_and_recovery(self):
        a=observation_matrix(DEPTHS[0])
        self.assertTrue(np.all(np.triu(a,1)==0))
        q=np.sin(np.arange(N))
        fits=Inversion(a).solve(a@q,0)
        for est in fits.values():
            np.testing.assert_allclose(est.flux,q,atol=1e-11)

    def test_noise_only_solution(self):
        fits=Inversion(observation_matrix(.0015)).solve(np.zeros(N), .02)
        for est in fits.values():
            np.testing.assert_array_equal(est.flux,np.zeros(N))


if __name__=="__main__":
    unittest.main()
