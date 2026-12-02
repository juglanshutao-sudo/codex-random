import unittest

from paraxial import compare
from refracted import Scenario


class ParaxialTest(unittest.TestCase):
    def test_equal_speeds_exact_route_and_upper_time_bound(self):
        comparison = compare(Scenario(300, 700, 10, 1500, 1500))
        self.assertAlmostEqual(comparison.quadratic_crossing_m, 3)
        self.assertAlmostEqual(comparison.relative_route_error, 0)
        self.assertGreater(comparison.quadratic_seconds, comparison.exact_seconds)

    def test_near_normal_small_angle_geometry(self):
        comparison = compare(Scenario(300, 700, -30, 1500, 6000))
        self.assertAlmostEqual(comparison.quadratic_crossing_m, -30 * (300 / 3100))
        self.assertLess(comparison.relative_route_error, 1e-4)
        self.assertLess(comparison.relative_quadratic_time_error, 1e-6)

    def test_long_offset_exposes_small_angle_limits(self):
        comparison = compare(Scenario(500, 500, 4000, 1500, 6000))
        self.assertGreater(comparison.predicted_max_tangent, 1)
        self.assertGreater(comparison.relative_quadratic_time_error, 0.2)
        self.assertGreater(comparison.relative_route_error, 0.1)
