import unittest

import numpy as np

from robustness import KIT, arrangement, baseline_split, static_mask
from separator import load_model


class RobustnessTest(unittest.TestCase):
    def test_time_invariant_baseline_preserves_waveform_including_edges(self):
        model = load_model(KIT / "kit.npz")
        wave = np.random.default_rng(21).uniform(-.2, .2, 4027)
        masks = static_mask(model)
        np.testing.assert_allclose(masks.sum(axis=0), 1., atol=1e-12)
        np.testing.assert_allclose(baseline_split(wave, model.size, masks).sum(axis=0), wave, atol=1e-12)

    def test_holdout_is_reproducible_and_changes_across_seeds(self):
        labels = ["hat", "kick", "snare"]
        a, noise = arrangement(labels, 39103)
        b, same_noise = arrangement(labels, 39103)
        c, _ = arrangement(labels, 63313)
        np.testing.assert_equal(a, b)
        np.testing.assert_equal(noise, same_noise)
        self.assertFalse(np.array_equal(a, c))
        self.assertAlmostEqual(np.sqrt(np.mean(noise ** 2)), 1., places=12)
