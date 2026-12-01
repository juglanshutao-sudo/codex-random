import math
import unittest

from refracted import Scenario, audit, trace


class TraceTest(unittest.TestCase):
    def test_equal_speeds_match_straight_line(self):
        result = trace(Scenario(300, 800, 900, 1500, 1500))
        self.assertAlmostEqual(result.crossing_m, 900 * (300 / 1100))
        self.assertAlmostEqual(result.best_seconds, math.hypot(900, 1100) / 1500)
        self.assertAlmostEqual(result.straight_penalty_percent, 0)

    def test_normal_incidence(self):
        result = trace(Scenario(25, 60, 0, 1500, 3800))
        self.assertEqual(result.crossing_m, 0)
        self.assertAlmostEqual(result.best_seconds, 25 / 1500 + 60 / 3800)

    def test_velocity_contrast_beats_straight_line(self):
        scenario = Scenario(500, 500, 1500, 1500, 6000)
        result = trace(scenario)
        self.assertLess(result.crossing_m, result.straight_crossing_m)
        self.assertGreater(result.straight_penalty_percent, 2)
        self.assertLess(result.normalized_snell_residual, 1e-12)
        self.assertTrue(audit(scenario, result).within_tolerance)

    def test_mirror_and_reverse(self):
        forward = trace(Scenario(350, 650, 1200, 1800, 3600))
        reflected = trace(Scenario(350, 650, -1200, 1800, 3600))
        backward = trace(Scenario(650, 350, -1200, 3600, 1800))
        self.assertAlmostEqual(forward.crossing_m, -reflected.crossing_m)
        self.assertAlmostEqual(forward.crossing_m, 1200 + backward.crossing_m)
        self.assertAlmostEqual(forward.best_seconds, backward.best_seconds)

    def test_near_grazing(self):
        scenario = Scenario(2, 120, -100000, 6000, 1400)
        result = trace(scenario)
        self.assertTrue(audit(scenario, result).within_tolerance)
        self.assertGreater(result.source_angle_deg, 89.9)

    def test_invalid_inputs(self):
        for arguments in [(0, 1, 1, 1, 1), (1, 1, math.nan, 1, 1), (1, 1, 1, -1, 1)]:
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                Scenario(*arguments)


if __name__ == "__main__":
    unittest.main()
