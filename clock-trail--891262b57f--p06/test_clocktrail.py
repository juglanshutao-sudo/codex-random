import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import clocktrail as ct

HERE = Path(__file__).resolve().parent
SAMPLES = HERE/'samples'


def fixture(xml):
    return ('<gpx><trk><trkseg>'+xml+'</trkseg></trk></gpx>').encode()


def fix(second, longitude=1):
    return f'<trkpt lat="0" lon="{longitude}"><time>2020-01-01T00:00:{second:02}Z</time></trkpt>'


class TimeAndTrack(unittest.TestCase):
    def test_explicit_zone_and_subseconds(self):
        self.assertEqual(ct.timestamp('2020-01-01T00:12:34.123456','+12:45'),
                         ct.timestamp('2019-12-31T11:27:34.123456Z'))
        for stamp in ['2020-01-01','2020-02-30T00:00:00Z','2020-01-01T00:00:00+01:99']:
            with self.assertRaises(ValueError):
                ct.timestamp(stamp)

    def test_anchors_piecewise(self):
        data = b'camera,session,local,zone,utc,bound_s\n'
        for a,b in [(0,2),(20,24),(40,40)]:
            data += f'A,x,2020-01-01T00:00:{a:02},Z,2020-01-01T00:00:{b:02}Z,0.5\n'.encode()
        c = ct.clocks(data)[('A','x')]
        t,bound,mode,offset,drift = c.predict('2020-01-01T00:00:30',0,0)
        self.assertEqual(t,ct.timestamp('2020-01-01T00:00:32Z'))
        self.assertEqual((bound,mode,offset,drift),(0.5,'bracket',2,-200000))
        self.assertIsNone(c.predict('2020-01-01T00:00:41',100,100))

    def test_single_anchor_horizon_closed(self):
        c = ct.clocks((SAMPLES/'anchors.csv').read_bytes())[('shore','am')]
        self.assertIsNotNone(c.predict('2025-07-10T09:03:11',10,100))
        self.assertIsNone(c.predict('2025-07-10T09:03:11.000001',10,100))

    def test_gap_and_missing_fix(self):
        g = fixture(fix(0)+fix(10)+fix(21)+'<trkpt lat="0" lon="1"/>'+fix(25)+fix(28))
        groups, breaks = ct.read_gpx(g,'g',10)
        self.assertEqual([len(r.points) for r in groups],[2,1,2])
        self.assertEqual(breaks,{'max_gap':1,'untimed_or_no_fix':1})
        self.assertEqual(groups[0].position(groups[0].times[0])[2:],(0,1))

    def test_ambiguous_half_turn(self):
        runs,_ = ct.read_gpx(fixture(fix(0,0)+fix(10,180)),'g',10)
        self.assertEqual(runs[0].position(ct.timestamp('2020-01-01T00:00:05Z'))[2:], (None,None))

    def test_reject_corrupt_track(self):
        for content in [fix(2)+fix(1),fix(2)+fix(2),fix(1,'nan'),fix(1,192)]:
            with self.assertRaises(ValueError):
                ct.read_gpx(fixture(content),'g',60)

    def test_bad_anchor_session(self):
        raw = (SAMPLES/'anchors.csv').read_text().splitlines()
        for bad in [raw[1],raw[2].replace('+12:00','+01:00'),raw[2].replace('00:10:00.120Z','00:00:00Z'),
                    raw[2].replace(',0.4',',inf')]:
            with self.assertRaises(ValueError):
                ct.clocks(('\n'.join(raw[:2]+[bad])+'\n').encode())


class CLI(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def run_cli(self, name, *extra):
        return subprocess.run([sys.executable,'-B',str(HERE/'clocktrail.py'),'--photos',str(SAMPLES/'photos.csv'),
                               '--anchors',str(SAMPLES/'anchors.csv'),'--gpx',str(SAMPLES/'transect.gpx'),
                               '--out',str(self.root/name),*map(str,extra)],capture_output=True,text=True)

    def test_public_batch(self):
        def digests():
            return [sha256(p.read_bytes()).hexdigest() for p in sorted(SAMPLES.rglob("*")) if p.is_file()]
        before = digests()
        cmd = self.run_cli('results')
        self.assertEqual(cmd.returncode,0,cmd.stderr)
        self.assertEqual(digests(),before)
        out = self.root/'results'
        with (out/'review.csv').open() as f:
            rows = list(csv.DictReader(f))
        geo = json.loads((out/'positions.geojson').read_bytes())
        report = json.loads((out/'quality.json').read_bytes())
        self.assertEqual((report['photos'],report['located']),(9,3))
        self.assertEqual(len(geo['features']),3)
        self.assertEqual(rows[0]['status'],'clock_window_crosses_edge')
        self.assertEqual(geo['features'][0]['geometry']['coordinates'],[-180.0,-16.4])
        self.assertEqual(rows[1]['drift_ppm'],'200.0')
        self.assertEqual(rows[1]['gap_s'],'40.008')
        self.assertEqual(rows[1]['clock_bound_s'],'0.206667')
        self.assertEqual(rows[2]['status'],rows[4]['status'])
        self.assertEqual(rows[5]['status'],'multiple_tracks')
        self.assertEqual(len(rows[5]['candidates'].split('|')),2)
        self.assertEqual([r['status'] for r in rows[6:]],['outside_clock_support','located','no_clock'])
        self.assertTrue(all(r['latitude']=='' for r in rows if r['status']!='located'))
        names = {p.name:p.read_bytes() for p in out.iterdir()}
        self.assertEqual(self.run_cli('results').returncode,2)
        self.assertEqual({p.name:p.read_bytes() for p in out.iterdir()},names)
        self.assertEqual(self.run_cli('replay').returncode,0)
        self.assertEqual({p.name:p.read_bytes() for p in (self.root/'replay').iterdir()},names)

    def test_repeated_gpx_keeps_conflict(self):
        self.assertEqual(self.run_cli('double','--gpx',SAMPLES/'transect.gpx').returncode,0)
        report = json.loads((self.root/'double'/'quality.json').read_bytes())
        self.assertEqual(report['located'],0)

    def test_validation_leaves_no_partial_result(self):
        bad = self.root/'bad.csv'
        bad.write_text('camera,session,file,local\nX,Y,Z,2025-02-30T00:00:00\n')
        for args in [('--photos',bad),('--max-gap','nan'),('--single-drift-ppm','-1')]:
            res = self.run_cli('invalid',*args)
            self.assertEqual(res.returncode,2,res.stdout)
            self.assertFalse((self.root/'invalid').exists())
            self.assertNotIn('Traceback',res.stderr)


if __name__ == '__main__':
    unittest.main()
