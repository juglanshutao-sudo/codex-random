import unittest

import numpy as np

from probes import blur_periodic, scale_rows


class ScaleProbe(unittest.TestCase):
    def test_identity_flux_shift_and_impulse(self):
        impulse = np.zeros((7,9,3))
        impulse[3,4,:] = [1,.5,.2]
        np.testing.assert_array_equal(blur_periodic(impulse,0),impulse)
        for sigma in [.35,1,3]:
            blurred = blur_periodic(impulse,sigma)
            np.testing.assert_allclose(blurred.sum(axis=(0,1)),[1,.5,.2],atol=1e-13)
            np.testing.assert_allclose(np.roll(blurred,4,1),blur_periodic(np.roll(impulse,4,1),sigma))
            self.assertGreater(blurred[3,4,0],blurred[3,3,0])

    def test_rank_reversal(self):
        rows = {(r["fixture"],r["cell"],r["sigma"],r["method"]):r["de76_rms"] for r in scale_rows()}
        self.assertLess(rows["neutral",1,0,"code"],rows["neutral",1,0,"linear"])
        self.assertGreater(rows["neutral",1,2,"code"],rows["neutral",1,2,"linear"])
