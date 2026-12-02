import math
import random
import unittest

from spatial import EARTH_M, Site, SiteIndex


def baseline(lat1, lon1, lat2, lon2):
    """Independent all-pairs oracle using the haversine formula."""
    a, b = math.radians(lat1), math.radians(lat2)
    h = math.sin((b - a) / 2)**2 + math.cos(a) * math.cos(b) * math.sin(math.radians(lon2-lon1)/2)**2
    return 2 * EARTH_M * math.asin(math.sqrt(min(1, h)))


class SpatialTests(unittest.TestCase):
    def test_index_against_all_pairs(self):
        rng = random.Random(1708)
        sites = [Site(str(i), "test", rng.uniform(-90, 90), rng.uniform(-180, 180)) for i in range(120)]
        index = SiteIndex(sites)
        for limit in (0, 5_000, 900_000, 5_000_000, math.pi * EARTH_M, 1e300):
            for _ in range(20):
                lat, lon = rng.uniform(-90, 90), rng.uniform(-180, 180)
                expected = sorted((baseline(lat, lon, s.lat, s.lon), s.id) for s in sites)
                nearest, matches = index.query(lat, lon, limit)
                self.assertEqual(nearest.site.id, expected[0][1])
                self.assertAlmostEqual(nearest.metres, expected[0][0], places=5)
                self.assertEqual([m.site.id for m in matches], [i for d, i in expected if d <= limit])

    def test_dateline_poles_ties_antipode(self):
        sites = [Site("B", "B", 0, -179.9999), Site("A", "A", 0, -179.9999)]
        nearest, matches = SiteIndex(sites).query(0, 179.9999, 23)
        self.assertEqual(nearest.site.id, "A")
        self.assertAlmostEqual(nearest.metres, 22.239016, places=5)
        self.assertEqual([m.site.id for m in matches], ["A", "B"])
        north = SiteIndex([Site("N", "Pole", 90, -80)])
        self.assertEqual(north.query(90, 45, 0)[0].metres, 0.0)
        self.assertAlmostEqual(north.query(-90, 150, 0)[0].metres, math.pi * EARTH_M)
