import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_stations import D, ROOT, fixture


class SurveyGrid(unittest.TestCase):
    def export(self, data, spacing, *options):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root/"in.gpx").write_bytes(data)
        result = subprocess.run([sys.executable,str(ROOT/"trail_stations.py"),str(root/"in.gpx"),
                                 "--spacing",str(spacing),"--out",str(root/"out"),*options],
                                capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        with (root/"out/stations.csv").open() as f:
            return list(csv.DictReader(f))

    def test_shifted_grid_crosses_gap_without_charging_gap(self):
        r=self.export(fixture([[[(0,0),(0,1)],[(0,100),(0,100),(0,102)]]]),D,
                      "--offset",str(.25*D),"--mode","cumulative","--grid-only")
        self.assertEqual([float(x["lon"]) for x in r],[.25,100.25,101.25])
        self.assertEqual([(x["source_from"],x["source_to"]) for x in r],[("1","2"),("2","3"),("2","3")])
        self.assertAlmostEqual(float(r[-1]["fraction"]),.625,places=10)

    def test_offset_beyond_short_segment_leaves_header_and_track(self):
        self.assertEqual(self.export(fixture([[[(0,0),(0,.01)]]]),2000,
                                     "--offset","1500","--grid-only"),[])

    def test_waypoint_on_vertex_identifies_single_source_point(self):
        r=self.export(fixture([[[(0,0),(0,1),(0,1),(0,2)]]]),D)
        self.assertEqual([(x["source_from"],x["source_to"]) for x in r],
                         [("1","1"),("2","2"),("4","4")])
        self.assertTrue(all(float(x["fraction"])==0 for x in r))
