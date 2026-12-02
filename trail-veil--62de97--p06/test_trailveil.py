import math
from pathlib import Path
import random
import tempfile
import unittest
import xml.dom.minidom as DOM

from geometry import Zone, clip, vec, coordinate
from trailveil import publish


def haversine(a, b):
    x, y = map(math.radians, a)
    u, v = map(math.radians, b)
    h = math.sin((u-x)/2)**2 + math.cos(x)*math.cos(u)*math.sin((v-y)/2)**2
    return 2*6371008.8*math.asin(math.sqrt(min(1,h)))


def midway(a, b, t):
    # Normalized chord samples sweep the same minor arc, with different spacing.
    a, b = vec(a), vec(b)
    return coordinate(tuple((1-t)*x+t*y for x,y in zip(a,b)))


class GeometryTests(unittest.TestCase):
    def test_sparse_dateline(self):
        z = Zone(0, 180, 800)
        parts = clip((0,179.95), (0,-179.95), [z])
        self.assertEqual(len(parts), 2)
        for p in [parts[0][1], parts[1][0]]:
            self.assertAlmostEqual(haversine(p,(0,180)),805,places=5)

    def test_multiple_overlap_and_order(self):
        z = [Zone(0, -0.03, 1000), Zone(0, -0.02, 1000), Zone(0, 0.05, 800)]
        pieces = clip((0,-0.1), (0,0.1), z)
        self.assertEqual(len(pieces),3)
        self.assertEqual(pieces, clip((0,-0.1),(0,0.1),list(reversed(z))))
        self.assertTrue(all(b[1]>a[1] for a,b in pieces))

    def test_antipodal_and_polar(self):
        with self.assertRaises(ValueError):
            clip((0,0),(0,180),[Zone(0,0,100)])
        pieces = clip((89.9,0),(89.9,180),[Zone(90,0,2000)])
        self.assertEqual(len(pieces),2)
        self.assertAlmostEqual(pieces[0][1][0],pieces[1][0][0],places=9)

    def test_seeded_sweep(self):
        rng = random.Random(10429)
        for _ in range(180):
            start, end = [(rng.uniform(-80,80),rng.uniform(-180,180)) for _ in range(2)]
            center = midway(start,end,rng.uniform(.2,.8))
            r = rng.uniform(10,50000)
            parts = clip(start,end,[Zone(*center,r)])
            self.assertEqual(len(parts),2)
            for a,b in parts:
                for j in range(51):
                    self.assertGreater(haversine(center,midway(a,b,j/50)),r)
            for boundary in (parts[0][1],parts[1][0]):
                self.assertAlmostEqual(haversine(boundary,center),r+5,places=4)


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(self.sandbox.cleanup)
        self.out = Path(self.sandbox.name)/"public.gpx"
        self.src = Path(self.sandbox.name)/"input.gpx"
        self.fixture = Path(__file__).parent/"examples/fieldwalk.gpx"

    def test_reopen_and_audit(self):
        stats = publish(self.fixture,self.out,[Zone(0,0,500)])
        self.assertEqual(stats,dict(source_segments=2,source_points=6,published_tracks=3,published_points=8))
        raw = self.out.read_text()
        self.assertNotIn("PRIVATE_CANARY",raw)
        self.assertNotIn("2030",raw)
        doc = DOM.parseString(raw)
        self.assertEqual({el.localName for el in doc.getElementsByTagName("*")},{"gpx","trk","trkseg","trkpt"})
        for seg in doc.getElementsByTagName("trkseg"):
            pts = []
            for node in seg.getElementsByTagName("trkpt"):
                self.assertEqual(set(node.attributes.keys()),{"lat","lon"})
                pts.append(tuple(float(node.getAttribute(k)) for k in ("lat","lon")))
            for a,b in zip(pts,pts[1:]):
                for i in range(101):
                    self.assertGreater(haversine((0,0),midway(a,b,i/100)),500)

    def test_all_hidden_and_source_safety(self):
        stats = publish(self.fixture,self.out,[Zone(0,0,10000)])
        self.assertEqual(stats["published_points"],0)
        with self.assertRaises(ValueError):
            publish(self.fixture,self.fixture,[Zone(0,0,1)])

    def test_failure_preserves_previous_result(self):
        self.out.write_text("previous export")
        for modified in (self.fixture.read_text().replace('lat="0.003"','lat="nan"'),
                         self.fixture.read_text().replace('<gpx ', '<!DOCTYPE gpx><gpx '),
                         '<gpx/>'):
            self.src.write_text(modified)
            with self.assertRaises(ValueError):
                publish(self.src,self.out,[Zone(0,0,50)])
            self.assertEqual(self.out.read_text(),"previous export")

    def test_single_point_gpx10(self):
        self.src.write_text('<gpx xmlns="http://www.topografix.com/GPX/1/0"><trk><trkseg>'
                            '<trkpt lat="10" lon="10"/></trkseg></trk></gpx>')
        self.assertEqual(publish(self.src,self.out,[Zone(0,0,500)])["published_points"],1)


if __name__=="__main__":
    unittest.main()
