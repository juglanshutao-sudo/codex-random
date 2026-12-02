import math
import unittest

from geometry import interval, length


class WheelGeometry(unittest.TestCase):
    def test_bench_oracle(self):
        for distance, expected in [(36, 294.497162), (18, 292.842242)]:
            self.assertAlmostEqual(length(600, 44, distance, 32, 3, 0), expected, places=6)

    def test_independent_cartesian_oracle(self):
        for holes in (16, 20, 28, 32, 36, 48):
            for crosses in range(holes // 8 + 1):
                theta = math.tau * crosses / (holes // 2)
                for erd, pcd, distance in [(300, 85, 18), (600, 50, 36), (605, 94, 23.4)]:
                    hub = (pcd / 2 * math.cos(theta), pcd / 2 * math.sin(theta), distance)
                    expected = math.dist((erd / 2, 0, 0), hub) - 1.3
                    self.assertAlmostEqual(length(erd, pcd, distance, holes, crosses, 2.6), expected)

    def test_pcd_interval_interior_minimum(self):
        # Angle 72 degrees. The closest flange radius lies inside [80, 105].
        low, high = interval((600, 601), (160, 210), (18, 20), 20, 2, (2.4, 2.8))
        theta = math.radians(72)
        self.assertAlmostEqual(low, math.hypot(300 * math.sin(theta), 18) - 1.4)
        for e in (600, 600.5, 601):
            for p in range(160, 211):
                for d in (18, 19, 20):
                    for h in (2.4, 2.6, 2.8):
                        self.assertLessEqual(low - 1e-9, length(e, p, d, 20, 2, h))
                        self.assertGreaterEqual(high + 1e-9, length(e, p, d, 20, 2, h))
        self.assertAlmostEqual(high, max(length(601, p, 20, 20, 2, 2.4) for p in (160, 210)))


if __name__ == "__main__":
    unittest.main()
