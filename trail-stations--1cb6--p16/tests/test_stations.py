import csv
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
NS = "http://www.topografix.com/GPX/1/1"
D = math.pi * 6371008.8 / 180


def fixture(tracks):
    root = ET.Element("gpx", xmlns=NS, version="1.1", creator="analytic")
    for segments in tracks:
        track = ET.SubElement(root, "trk")
        for pts in segments:
            seg = ET.SubElement(track, "trkseg")
            for lat, lon in pts:
                ET.SubElement(seg, "trkpt", lat=str(lat), lon=str(lon))
    return ET.tostring(root)


class CLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.src = self.base / "sample.gpx"
        self.out = self.base / "result"

    def run_cli(self, source, spacing, *options, success=True):
        self.src.write_bytes(source)
        run = subprocess.run([sys.executable, str(ROOT / "trail_stations.py"),
                              str(self.src), "--spacing", str(spacing),
                              "--out", str(self.out), *options],
                             capture_output=True, text=True, timeout=12)
        if not success:
            self.assertNotEqual(run.returncode, 0)
            self.assertNotIn("Traceback", run.stderr)
            return run.stderr
        self.assertEqual(run.returncode, 0, run.stderr)
        with (self.out / "stations.csv").open() as stream:
            return list(csv.DictReader(stream))

    def test_antimeridian_midpoint_short_arc(self):
        r = self.run_cli(fixture([[[(0,179),(0,-179)]]]), D)
        self.assertEqual(len(r), 3)
        self.assertAlmostEqual(float(r[1]["lon"]), -180, places=8)
        self.assertAlmostEqual(float(r[-1]["segment_m"]), 2*D, places=5)
        self.assertEqual([x["boundary"] for x in r], ["start","","end"])
        self.assertTrue(all(x["on_grid"] == "1" for x in r))

    def test_high_latitude_great_circle(self):
        phi = math.radians(70)
        dist = math.acos(math.sin(phi)**2)*6371008.8
        r = self.run_cli(fixture([[[(70,-45),(70,45)]]]), dist/2)
        self.assertAlmostEqual(float(r[1]["lat"]),75.5672449567, places=7)
        self.assertAlmostEqual(float(r[1]["lon"]),0, places=8)

    def test_bent_path_with_repeats_and_vertex_hit(self):
        r = self.run_cli(fixture([[[(0,0),(0,1),(0,1),(1,1)]]]), D)
        self.assertEqual([(float(x["lat"]),float(x["lon"])) for x in r],[(0,0),(0,1),(1,1)])

    def test_cumulative_does_not_bridge_and_resets_new_track(self):
        source=fixture([[[(0,0),(0,1)], [], [(0,100),(0,102)]], [[(0,50),(0,51)]]])
        r=self.run_cli(source,1.5*D,"--mode","cumulative")
        self.assertEqual([(x["track"],x["segment"],float(x["lon"])) for x in r],
                         [("1","1",0),("1","1",1),("1","3",100),("1","3",100.5),("1","3",102),("2","1",50),("2","1",51)])
        self.assertAlmostEqual(float(r[1]["track_m"]),float(r[2]["track_m"]),places=6)
        self.assertEqual(float(r[-2]["track_m"]),0)

    def test_segment_mode_resets_grid(self):
        r=self.run_cli(fixture([[[(0,0),(0,1)],[(0,100),(0,102)]]]),1.5*D)
        self.assertEqual([float(x["lon"]) for x in r], [0,1,100,101.5,102])

    def test_zero_length_and_singleton(self):
        r=self.run_cli(fixture([[[(90,42),(90,-30)],[(2,3)]]]),5)
        self.assertEqual([(x["boundary"],float(x["segment_m"])) for x in r],[("both",0),("both",0)])

    def test_antipode_gives_source_location(self):
        err=self.run_cli(fixture([[[(0,0),(0,-180)]]]),100,success=False)
        self.assertIn("track 1 segment 1 edge 1",err)
        self.assertFalse(self.out.exists())

    def test_reject_invalid_coordinate(self):
        for lat,lon in [(91,0),(0,181),("NaN",0)]:
            with self.subTest(lat=lat,lon=lon):
                self.assertIn("point 2",self.run_cli(fixture([[[(0,0),(lat,lon)]]]),10,success=False))

    def test_existing_directory_kept(self):
        self.out.mkdir()
        marker=self.out/"user.txt"
        marker.write_text("mine")
        self.run_cli(fixture([[[(0,0),(0,1)]]]),10000,success=False)
        self.assertEqual(marker.read_text(),"mine")
        self.assertEqual(list(self.out.iterdir()),[marker])

    def test_real_track_preserved_and_csv_agrees_with_gpx(self):
        source=(ROOT/"examples/stone-mountain.gpx").read_bytes()
        r=self.run_cli(source,250)
        self.assertGreater(len(r),3)
        exported=ET.parse(self.out/"stations.gpx")
        self.assertEqual(len(exported.findall(".//{*}trkpt")),2400)
        w=exported.findall("{*}wpt")
        self.assertEqual([x["id"] for x in r],[x.findtext("{*}name") for x in w])
        self.assertEqual([x["lat"] for x in r],[x.get("lat") for x in w])
        self.assertTrue(exported.find("{*}metadata/{*}copyright") is not None)


if __name__ == "__main__":
    unittest.main()
