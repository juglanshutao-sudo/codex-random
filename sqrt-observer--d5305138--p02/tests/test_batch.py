import unittest
import numpy as np
from sqrt_observer.core import METHODS, Tracker, validate
from sqrt_observer.experiment import run_case, scenario
from sqrt_observer.reference import reference


class Conditioning(unittest.TestCase):
    def test_two_observations_as_one_gaussian(self):
        model,z,_ = scenario(.4,.1,93,2)
        a = validate(model)
        x,F,H,L,G,V = (a[k] for k in ('x','F','H','L','G','V'))
        p1 = F@L@L.T@F.T+G@G.T
        p2 = F@p1@F.T+G@G.T
        cross = F@p1
        off = H@cross@H.T
        noise = V@V.T
        S = np.block([[H@p1@H.T+noise,off.T],[off,H@p2@H.T+noise]])
        B = np.column_stack([cross@H.T,p2@H.T])
        joint_gain = np.linalg.solve(S,B.T).T
        mean = F@F@x+joint_gain@(z.ravel()-np.r_[H@F@x,H@F@F@x])
        cov = p2-joint_gain@B.T
        ref = reference(model,z)
        for val,target in zip(ref[-1],(mean,cov,joint_gain[:,-len(H):])):
            np.testing.assert_allclose(val,target,atol=2e-13)
        for method in METHODS:
            rows,status=run_case(model,z,ref,method,'float64',[1e6,1.,1e-6])
            self.assertIsNone(status['failure'])
            for k,target in zip(('x','P','K'),(mean,cov,joint_gain[:,-len(H):])):
                np.testing.assert_allclose(rows[-1][k],target,atol=5e-13)

    def test_first_step_failure_is_reported(self):
        # Zero posterior uncertainty plus noise underflow in float32.
        model=dict(x=[0],F=[[1]],H=[[1]],G=[[0]],L=[[0]],V=[[1e-28]])
        z=[[0.]]
        rows,status=run_case(model,z,reference(model,z),'joseph','float32',[1])
        self.assertEqual([],rows)
        self.assertEqual(1,status['failure']['step'])

    def test_scale_and_dimensions(self):
        model,z,_=scenario(1,.1,1,1)
        with self.assertRaises(ValueError):
            Tracker(model,'qr','float32',[1,-1,1])
        with self.assertRaises(ValueError):
            validate({**model,'G':[[0]]})
