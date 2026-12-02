import csv
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
NS="http://www.topografix.com/GPX/1/1"


class ExportIntegrity(unittest.TestCase):
    def test_repeat_export_distinguishes_preserved_waypoints(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            original=ROOT/"examples/stone-mountain.gpx"
            for out,spacing in [(d/"first",31),(d/"second",200)]:
                subprocess.run([sys.executable,str(ROOT/"trail_stations.py"),str(original),
                                "--spacing",str(spacing),"--out",str(out)],check=True,capture_output=True)
                original=out/"stations.gpx"
            names=[e.findtext("{*}name") for e in ET.parse(original).findall("{*}wpt")]
            with (out/"stations.csv").open() as f:
                self.assertTrue(all(names.count(r["id"])==1 for r in csv.DictReader(f)))

    def test_metadata_bounds_contains_high_latitude_arc(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            original=d/"input.gpx"
            original.write_text(f'<gpx xmlns="{NS}" version="1.1" creator="t"><metadata><bounds minlat="70" maxlat="70" minlon="-45" maxlon="45"/></metadata><trk><trkseg><trkpt lat="70" lon="-45"/><trkpt lat="70" lon="45"/></trkseg></trk></gpx>')
            subprocess.run([sys.executable,str(ROOT/"trail_stations.py"),str(original),
                            "--spacing","100000","--out",str(d/"out")],check=True,capture_output=True)
            result=ET.parse(d/"out/stations.gpx")
            bounds=result.find("{*}metadata/{*}bounds")
            for w in result.findall("{*}wpt"):
                self.assertLessEqual(float(w.get("lat")),float(bounds.get("maxlat")))
