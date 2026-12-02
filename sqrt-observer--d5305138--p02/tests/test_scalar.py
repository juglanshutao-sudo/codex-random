import unittest
import numpy as np
from sqrt_observer.core import Tracker

class Scalar(unittest.TestCase):
    def test_predict_then_condition(self):
        for method in ('qr','joseph','subtractive'):
            model = dict(x=[1], F=[[2]], H=[[1]], L=[[1]], G=[[1,2]], V=[[3]])
            t = Tracker(model,method,'float32',[1])
            x,p,k,v = t.step([8])
            for a, expected in zip((x,p,k,v), (5,4.5,0.5,6)):
                self.assertEqual(a.dtype,np.float32)
                np.testing.assert_allclose(a,expected,rtol=1e-6)
