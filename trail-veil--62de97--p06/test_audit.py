"""Offline checks against serialized GPX and the privacy-zone configuration."""
from io import BytesIO
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from audit import audit
from geometry import Zone

HERE = Path(__file__).resolve().parent


def document(segments):
    body = ''.join('<trk><trkseg>' + ''.join(
        f'<trkpt lat="{lat}" lon="{lon}" />' for lat, lon in segment
    ) + '</trkseg></trk>' for segment in segments)
    return (f'<gpx xmlns="http://www.topografix.com/GPX/1/1" version="1.1" '
            f'creator="Trail Veil">{body}</gpx>').encode()


class Verification(unittest.TestCase):
    def test_verify_actual_bytes_and_private_config(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory) / 'output.gpx'
            config = Path(directory) / 'private.json'
            config.write_text('[[0,0,500],[5,4,330]]')
            cli = [sys.executable, '-B', str(HERE / 'trailveil.py')]
            options = ['--zones-file', str(config)]
            subprocess.run(cli + [str(HERE/'examples/fieldwalk.gpx'), str(dest)] + options,
                           capture_output=True, check=True)
            checked = subprocess.run(cli + ['--verify', str(dest)] + options,
                                     capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(checked.stdout),
                             dict(verified=True, tracks=3, segments=3, points=8, edges=5, zones=2))
            bad = subprocess.run(cli + [str(dest), str(config)] + options, capture_output=True)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(json.loads(config.read_bytes()), [[0,0,500],[5,4,330]])

    def test_crossing_rejected_and_segment_break_observed(self):
        left, right = (0,-.02), (0,.02)
        zones = [Zone(8,8,500), Zone(0,0,500)]
        with self.assertRaisesRegex(ValueError, 'edge 1 intersects zone 2'):
            audit(BytesIO(document([[left,right]])), zones)
        self.assertEqual(audit(BytesIO(document([[left],[right]])), zones)['edges'],0)

    def test_tangent_endpoint_and_projection_outside_arc(self):
        # Arc starts just beyond the protected endpoint, then travels away.
        self.assertTrue(audit(BytesIO(document([[(0,.00454157),(0,.3)]])),
                              [Zone(0,0,500)])['verified'])
        with self.assertRaisesRegex(ValueError, 'point 2 intersects'):
            audit(BytesIO(document([[(0,.3),(0,.004)]])), [Zone(0,0,500)])
        with self.assertRaisesRegex(ValueError, 'edge 1 intersects'):
            audit(BytesIO(document([[(0,-.5),(0,.5)]])), [Zone(.004,0,500)])

    def test_boundary_dateline_and_empty(self):
        self.assertEqual(audit(BytesIO(document([])), [Zone(0,0,10)])['points'],0)
        with self.assertRaisesRegex(ValueError, 'edge 1 intersects'):
            audit(BytesIO(document([[(0,179.9),(0,-179.9)]])), [Zone(0,180,500)])
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            audit(BytesIO(document([[(0,0),(0,-180)]])), [Zone(20,10,50)])

    def test_metadata_in_previously_clean_export(self):
        data = document([[(1,1)]])
        for modified in (data.replace(b'<trk>', b'<trk><name>private</name>'),
                         data.replace(b'<trk>', b'<!-- private --><trk>'),
                         data.replace(b'<trkseg>', b'<trkseg source="private">')):
            with self.assertRaisesRegex(ValueError,'forbidden metadata'):
                audit(BytesIO(modified), [Zone(0,0,10)])


if __name__ == '__main__':
    unittest.main()
