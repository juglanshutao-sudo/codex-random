import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class ReviewRegression(unittest.TestCase):
    def test_fractional_and_integral_singleton_with_metadata_collision(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            photo = root/'photos.csv'
            anchors = root/'anchors.csv'
            gpx = root/'singleton.gpx'
            photo.write_text('camera,session,file,local,observer,status,photo.status\n'
                             'a,f,p.jpg,2026-12-01T00:00:05,boat-01,pending,external\n')
            gpx.write_text('<gpx><trk><trkseg><trkpt lat="35" lon="-80">'
                           '<time>2026-12-01T00:00:05Z</time></trkpt></trkseg></trk></gpx>')
            for name, extra, expected in [('frac','.000001','no_track_support'),('exact','','located')]:
                anchors.write_text('camera,session,local,zone,utc,bound_s,reference\n'
                                   'a,f,2026-12-01T00:00:00,Z,2026-12-01T00:00:00Z,0,watch-a\n'
                                   f'a,f,2026-12-01T00:00:10,Z,2026-12-01T00:00:10{extra}Z,0,watch-b\n')
                out = root/name
                subprocess.run([sys.executable,'-B',str(HERE/'clocktrail.py'),'--photos',photo,
                                '--anchors',anchors,'--gpx',gpx,'--out',out],check=True,capture_output=True)
                with (out/'review.csv').open() as f:
                    row = next(csv.DictReader(f))
                self.assertEqual(row['status'],expected)
                self.assertEqual(row['observer'],'boat-01')
                self.assertEqual(row['photo.photo.status'],'pending')
                self.assertEqual(row['photo.status'],'external')
                quality = json.loads((out/'quality.json').read_bytes())
                self.assertEqual(quality['clocks'][0]['anchors'][0]['metadata']['reference'],'watch-a')
                features = json.loads((out/'positions.geojson').read_bytes())['features']
                if expected == 'located':
                    self.assertEqual(row['utc_remainder_us'],'0')
                    self.assertEqual(features[0]['properties']['observer'],'boat-01')
                    self.assertEqual(features[0]['properties']['photo.photo.status'],'pending')
                else:
                    self.assertEqual(row['utc_remainder_us'],'1/2')
                    self.assertEqual(features,[])
