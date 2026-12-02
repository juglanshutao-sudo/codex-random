import random
import unittest

from coverage_map import Zone, rectangles


class PointOracle(unittest.TestCase):
    def test_against_pointwise_membership(self):
        rng = random.Random(219)
        for _ in range(40):
            zones = []
            for n in range(20):
                def interval():
                    return tuple(sorted(rng.choices(range(32), k=2)))
                zones.append(Zone(n + 1, interval(), interval(), n % 3 != 0))
            observed = {}
            for r in rectangles(zones, (4, 28), (3, 26)):
                for k in range(r["keys"][0], r["keys"][1]+1):
                    for v in range(r["velocities"][0], r["velocities"][1]+1):
                        self.assertNotIn((k,v), observed)
                        observed[k,v] = (r["definite"], r["possible"])
            for k in range(4,29):
                for v in range(3,27):
                    hits = [z for z in zones if z.keys[0] <= k <= z.keys[1]
                            and z.velocities[0] <= v <= z.velocities[1]]
                    self.assertEqual(observed[k,v], ([z.number for z in hits if z.certain],
                                                     [z.number for z in hits if not z.certain]))


if __name__ == "__main__":
    unittest.main()
