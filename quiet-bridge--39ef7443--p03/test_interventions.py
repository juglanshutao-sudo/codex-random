import unittest
import numpy as np
from interventions import interventions
from quietbridge import Transform, packets


class InterventionTests(unittest.TestCase):
    def test_fixed_bridge_pair_only_changes_packet(self):
        x, y = interventions("tone",7,192,.01)[2]
        np.testing.assert_array_equal(x[:608], y[:608])
        np.testing.assert_array_equal(x[608:], -y[608:])
        self.assertNotEqual(np.linalg.norm(x[416:608]), 0)
        with self.assertRaises(ValueError):
            packets("chirp",192,.01,1,flip="unknown")

    def test_pure_bridge_marker_reproduces_entire_original_difference(self):
        tr = Transform()
        contrasts = [abs(tr.analysis(x))-abs(tr.analysis(y))
                     for x,y in interventions("tone",7,192,.01)]
        np.testing.assert_array_equal(contrasts[0],contrasts[1])
        self.assertAlmostEqual(np.linalg.norm(contrasts[2]), .05016554405214784)
        np.testing.assert_array_equal(contrasts[3],0)
        np.testing.assert_array_equal(np.flatnonzero(np.any(contrasts[0]!=0,axis=1))*32,
                                      [480,512,544])

    def test_silence_positive_control(self):
        tr = Transform()
        for gap in (32,192):
            a,b = interventions("chirp",6,gap,0)[2]
            d = np.linalg.norm(abs(tr.analysis(a))-abs(tr.analysis(b)))
            if gap==192:
                self.assertEqual(d,0)
            else:
                self.assertGreater(d,1e-4)
