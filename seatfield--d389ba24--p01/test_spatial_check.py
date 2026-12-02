import unittest
import numpy as np
from seatfield import DIRECT, RIDGE, LATENCY
from spatial_check import fit_gain, probes


class SpatialControls(unittest.TestCase):
    def test_scalar_matches_augmented_least_squares(self):
        rng = np.random.default_rng(901)
        responses = [rng.normal(size=n) for n in (17, 23, 31)]
        targets = [np.eye(1, len(h), DIRECT).ravel() for h in responses]
        a = np.concatenate(responses + [[np.sqrt(len(responses) * RIDGE)]])
        b = np.concatenate(targets + [[0.]])
        scalar = np.linalg.lstsq(a[:, None], b, rcond=None)[0][0]
        g = fit_gain(responses)
        self.assertAlmostEqual(g[LATENCY], scalar)
        self.assertEqual(np.count_nonzero(g), 1)

    def test_sweep_does_not_leak_positions(self):
        points = list(probes("fresh"))
        xy = {(round(x, 6), round(y, 6)) for *_, x, y in points}
        self.assertEqual(len(points), len(xy))
        for p in ((.2, 0), (-.2, 0), (0, .2), (0, -.2)):
            self.assertNotIn(p, xy)
