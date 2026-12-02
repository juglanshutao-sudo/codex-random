from pathlib import Path
from decimal import Decimal
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from core import NS, analyze, distance, instant, parse

FIELD = HERE / 'samples/field-log.gpx'
DRIVE = HERE / 'samples/upstream-around-visnjan-with-car.gpx'


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)

    def cli(self, *args, ok=True):
        run = subprocess.run([sys.executable, '-B', str(HERE/'trace_breaks.py'), *map(str, args)],
                             cwd=self.work, text=True, capture_output=True, stdin=subprocess.DEVNULL)
        self.assertEqual(run.returncode, 0 if ok else 2, run.stderr + run.stdout)
        return run.stdout if ok else run.stderr

    def doc(self, name):
        return json.loads((self.work/name).read_bytes())

    def test_field_review_and_preservation(self):
        self.cli('scan', FIELD, '-o', 'a')
        report = self.doc('a')
        self.assertEqual([e['reasons'] for e in report['candidates']],
                         [['time-gap'], ['clock-reversed', 'distance-gap'], ['distance-gap'], ['distance-gap']])
        self.assertEqual(report['warnings'], [{'point':'T1.S1.P6','reason':'missing-time'},
                                               {'point':'T2.S1.P1','reason':'missing-time'}])
        self.cli('review','a','--cut','T1.S1.P4','T1.S1.P6','--keep-rest','-o','b')
        self.cli('apply',FIELD,'b','-o','out.gpx')
        before, after = ET.parse(FIELD).getroot(), ET.parse(self.work/'out.gpx').getroot()
        self.assertEqual([len(s.findall(NS+'trkpt')) for s in after.findall('.//'+NS+'trkseg')], [3,2,1,2,1,0])
        for key in ['trkpt','extensions','wpt','rte','metadata','name']:
            def content(root):
                return [ET.tostring(x).strip() for x in root.iter(NS+key)]
            self.assertEqual(content(before),content(after),key)
        self.cli('apply',FIELD,'b','-o','again.gpx')
        self.assertEqual((self.work/'out.gpx').read_bytes(),(self.work/'again.gpx').read_bytes())
        self.cli('scan','out.gpx','-o','next')
        self.assertEqual(len(self.doc('next')['candidates']),2)

    def test_preserve_measured_drive(self):
        self.cli('scan',DRIVE,'--seconds',60,'--meters',200,'-o','a')
        self.assertEqual([x['id'] for x in self.doc('a')['candidates']],['T1.S1.P32','T1.S1.P33'])
        self.cli('review','a','--cut','T1.S1.P32','--keep-rest','-o','b')
        self.cli('apply',DRIVE,'b','-o','drive.gpx')
        before, after = ET.parse(DRIVE), ET.parse(self.work/'drive.gpx')
        points = './/'+NS+'trkpt'
        self.assertEqual([ET.tostring(x) for x in before.findall(points)],[ET.tostring(x) for x in after.findall(points)])
        self.assertEqual([len(s.findall(NS+'trkpt')) for s in after.iter(NS+'trkseg')],[31,73])
        self.cli('scan',DRIVE,'-o','default')
        self.cli('apply',DRIVE,'default','-o','identical')
        self.assertEqual(DRIVE.read_bytes(),(self.work/'identical').read_bytes())

    def test_clocks_and_distance(self):
        raw = FIELD.read_bytes()
        r = analyze(parse(raw),raw,300,220)
        first = r['candidates'][0]
        self.assertEqual(first['id'],'T1.S1.P2')
        self.assertEqual(first['elapsed_s'],'0')
        self.assertAlmostEqual(first['distance_m'],222.390160,places=5)
        self.assertNotIn('T1.S1.P3',[e['id'] for e in r['candidates']])
        d=distance((0,179.999),(0,-179.999))
        self.assertNotIn('T1.S1.P2',[e['id'] for e in analyze(parse(raw),raw,300,d)['candidates']])
        self.assertEqual(instant('2025-02-01T04:15:00-05:00'), instant('2025-02-01T09:15:00Z'))
        self.assertEqual(instant('2025-02-01T04:15:00.0000001Z')[0]-instant('2025-02-01T04:15:00Z')[0],
                         Decimal('0.0000001'))
        for t in ['2025-02-01T04:15:00','bad','2025-02-01T04:15:00+11:60','2025-02-30T04:15:00Z']:
            self.assertEqual(instant(t)[1],'invalid-or-unzoned-time')

    def test_joint_evidence_and_v1_replay(self):
        self.cli('scan',DRIVE,'--seconds',60,'--meters',200,'--match','both','-o','drive')
        self.assertEqual(self.doc('drive')['candidates'],[])
        self.cli('scan',FIELD,'--seconds',300,'--meters',100,'--match','both','-o','field')
        events = self.doc('field')['candidates']
        self.assertEqual([e['id'] for e in events], ['T1.S1.P4','T1.S1.P5'])
        self.assertEqual(events[0]['reasons'],['time-gap','distance-gap'])
        self.assertIn('clock-reversed',events[1]['reasons'])
        self.cli('review','field','--cut','T1.S1.P4','--keep-rest','-o','decided')
        self.cli('apply',FIELD,'decided','-o','combined.gpx')
        self.cli('apply',FIELD,HERE/'evidence/decisions.json','-o','legacy.gpx')
        self.assertEqual((self.work/'legacy.gpx').read_bytes(),(HERE/'evidence/split.gpx').read_bytes())

    def test_reject_damaged_and_unreviewed(self):
        self.cli('scan',FIELD,'-o','a')
        self.assertIn('required',self.cli('apply',FIELD,'a','-o','absent',ok=False))
        self.assertFalse((self.work/'absent').exists())
        for flag in [('--cut','T1.S2.P2'),('--keep','bogus'),('--cut','T1.S1.P4','--keep','T1.S1.P4')]:
            self.cli('review','a',*flag,'-o','absent',ok=False)
        self.cli('review','a','--keep-rest','-o','b')
        (self.work/'changed.gpx').write_bytes(FIELD.read_bytes()+b'\n')
        self.assertIn('SHA-256',self.cli('apply','changed.gpx','b','-o','absent',ok=False))
        plan = self.doc('b')
        plan['candidates'][0]['distance_m'] = 0
        (self.work/'modified').write_text(json.dumps(plan))
        self.assertIn('differ',self.cli('apply',FIELD,'modified','-o','absent',ok=False))
        initial = (self.work/'a').read_bytes()
        self.assertIn('already exists',self.cli('apply',FIELD,'b','-o','a',ok=False))
        self.assertEqual(initial,(self.work/'a').read_bytes())
        for invalid in [b'<broken',b'<gpx version="1.0"/>', FIELD.read_bytes().replace(b'lat="0"',b'lat="nan"'),
                        FIELD.read_bytes().replace(b'<gpx xmlns',b'<!DOCTYPE gpx><gpx xmlns')]:
            (self.work/'bad').write_bytes(invalid)
            self.cli('scan','bad','-o','absent',ok=False)
        self.assertFalse((self.work/'absent').exists())
        for v in ['inf','nan','-1']:
            self.cli('scan',FIELD,'--seconds',v,'-o','absent',ok=False)


if __name__ == '__main__':
    unittest.main()
