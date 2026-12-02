import unittest
import numpy as np
from singularity_route.model import fk, jacobian

class JacobianTest(unittest.TestCase):
    def test_geometry(self):
        l = np.array([.5,.3,.2])
        np.testing.assert_allclose(fk(l,[0,np.pi/2,-np.pi/2]), [.7,.3], atol=1e-14)
        for q in [np.zeros(3), np.array([.37,-.1,.7]), np.array([.01,1e-5,0])]:
            cols = [(fk(l,q+h)-fk(l,q-h))/2e-6 for h in np.eye(3)*1e-6]
            np.testing.assert_allclose(jacobian(l,q),np.array(cols).T,atol=2e-10)
