import math
import unittest

import continuity


class KilledDensityTests(unittest.TestCase):
    def test_one_observation_has_exact_normal_target(self):
        for h in (0.05, 0.5, 1., 2.):
            exact = .5*math.erfc(h/math.sqrt(2))
            self.assertAlmostEqual(continuity.discrete(h, 1, 2048), exact, places=6)

    def test_two_dates_near_zero_orthant_probability(self):
        # P(W_0.5 < 0, W_1 < 0) = 1/4 + arcsin(1/sqrt(2))/(2*pi) = 3/8.
        self.assertAlmostEqual(continuity.discrete(1e-10, 2, 2048), 5/8, places=6)
