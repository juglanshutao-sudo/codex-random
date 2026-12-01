import math
import unittest

import numpy as np

from heat_compass import advance, cosine, tuned_ratio, simulate


class HeatTests(unittest.TestCase):
    def test_one_stencil_step_wraps_both_axes(self):
        field = np.zeros((8, 8))
        field[0, 0] = 1
        got, _ = advance(field, "fd-forward", 0.125, 1)
        expected = np.zeros_like(field)
        expected[0, 0] = 0.5
        for pos in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            expected[pos] = 0.125
        np.testing.assert_array_equal(got, expected)
        self.assertEqual(field[0, 0], 1)

    def test_each_method_preserves_random_mean(self):
        field = np.random.default_rng(918).normal(2, 0.3, size=(25, 25))
        for method in ("fd-forward", "fd-backward", "spectral-backward", "fd-exact-time"):
            got, drift = advance(field, method, .17, 11)
            self.assertLess(drift, 2e-14)
            self.assertAlmostEqual(got.mean(), field.mean(), places=13)

    def test_independent_amplification_of_oblique_mode(self):
        n, r, steps = 32, .125, 11
        field = cosine(n, -2, 3)
        fd = 4*r*(math.sin(2*math.pi/n)**2+math.sin(3*math.pi/n)**2)
        sp = r/n**2*4*math.pi**2*13
        for method, factor in (("fd-forward", 1-fd), ("fd-backward", 1/(1+fd)),
                               ("spectral-backward", 1/(1+sp)), ("fd-exact-time", math.exp(-fd))):
            got, _ = advance(field, method, r, steps)
            np.testing.assert_allclose(got, field*factor**steps, atol=2e-14, rtol=0)

    def test_ratio_and_rotations(self):
        for mode, expected in [((1, 0), 1/6), ((1, 1), 1/12), ((-1, 2), 17/150)]:
            self.assertAlmostEqual(tuned_ratio(*mode), expected)

    def test_mixed_field_detects_untuned_direction(self):
        rows = [simulate(n, 1/6, round(n*n/16), [(1, 0, 1.), (1, 1, .5)], "fd-forward")
                for n in (24, 48)]
        self.assertGreater(math.log2(rows[0]["relative_rms"]/rows[1]["relative_rms"]), 1.95)
        self.assertLess(math.log2(rows[0]["relative_rms"]/rows[1]["relative_rms"]), 2.05)

    def test_nyquist_growth_at_and_beyond_boundary(self):
        field = (-1.)**np.indices((24, 24)).sum(axis=0)
        for r in (.24, .25, .26):
            got, _ = advance(field, "fd-forward", r, 11)
            np.testing.assert_allclose(got, field*(1-8*r)**11, rtol=1e-13)

    def test_ambiguous_cosine_superposition_is_rejected(self):
        for modes in ([], [(1, 0, 1.), (-1, 0, .5)], [(1, 0, 0.)]):
            with self.subTest(modes=modes), self.assertRaises(ValueError):
                simulate(16, .1, 3, modes, "fd-forward")

    def test_zero_mode_ratio_and_aliased_mode_rejected(self):
        with self.assertRaises(ValueError):
            tuned_ratio(0, 0)
        with self.assertRaises(ValueError):
            simulate(16, .1, 1, [(8, 0, 1.)], "fd-forward")


if __name__ == "__main__":
    unittest.main()
