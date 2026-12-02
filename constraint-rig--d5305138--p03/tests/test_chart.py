import unittest
import numpy as np
from constraint_rig.chart import chart

class ChartTests(unittest.TestCase):
    def test_parallelogram(self):
        angle = 0.7
        # For this orientation the plus intersection is B + (2,0).
        q, tangent, curvature = chart((0,0),(2,0),(1,2,1),angle,1)
        radial = np.array([np.cos(angle),np.sin(angle)])
        expected = np.array([-radial[1],radial[0]])
        np.testing.assert_allclose(q, np.r_[radial,radial+[2,0]])
        np.testing.assert_allclose(tangent,np.tile(expected,2))
        np.testing.assert_allclose(curvature,np.tile(-radial,2))

    def test_exact_toggle_rejected(self):
        with self.assertRaisesRegex(ValueError,'tangen'):
            chart((0,0),(3,0),(1,1,1),0,1)
