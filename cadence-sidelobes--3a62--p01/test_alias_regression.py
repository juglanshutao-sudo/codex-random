import unittest

import numpy as np

import cadence as c
from test_cadence import ROOT


class AliasRegressions(unittest.TestCase):
    def test_rank_one_models_and_tied_order_under_full_and_skipped_exposures(self):
        t = c.read_times([2,3]*48)
        values = np.stack([(t % 5 == 2).astype(float), (t % 5 == 0).astype(float)])
        keep = np.ones((2,len(t)), dtype=bool)
        keep[1,1:20] = False
        full_grid = np.arange(58,884)
        for bins in (full_grid, np.array([768,384])):
            freq, power = c.detector(t, values, keep, bins)
            np.testing.assert_allclose(freq, .2, atol=0, rtol=0)
            np.testing.assert_allclose(power, 1, atol=5e-15)

    def test_numerically_equal_full_rank_models_choose_low_frequency(self):
        t = c.read_times([2,3]*48)
        phase = 2*np.pi*((3*t) % 10)/10
        values = np.vstack([np.cos(phase+.31), np.sin(phase+.72)])
        keep = np.ones_like(values, dtype=bool)
        keep[1,2:21] = False
        freq, power = c.detector(t, values, keep, np.array([576,192]))
        np.testing.assert_allclose(freq,.1,atol=0,rtol=0)
        np.testing.assert_allclose(power,1,atol=5e-15)

    def test_group_three_trial_62_complete_is_canonical_miss(self):
        t = c.read_times([2,3]*48)
        with np.load(ROOT/"demo/paired_inputs.npz") as raw:
            f, phi = raw["g3_true"][62], raw["g3_phase"][62]
            noise = raw["g3_noise"][62]
        y = 3 + np.cos(2*np.pi*f*t+phi) + noise
        freq, power = c.detector(t, y[None,:], np.ones((1,len(t)), bool), np.arange(58,884))
        self.assertEqual(freq[0], .1)
        self.assertGreater(abs(freq[0]-f), 1/c.T)
        two_classes = (t % 5 == 0).astype(float)
        sign = np.where(t%10 < 5, 1., -1.)
        x = np.column_stack([np.ones(t.size), two_classes*sign, (1-two_classes)*sign])
        residual = y - x@np.linalg.lstsq(x,y,rcond=None)[0]
        self.assertAlmostEqual(power[0], 1 - np.var(residual)/np.var(y), places=13)
