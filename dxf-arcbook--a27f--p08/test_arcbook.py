import csv
import io
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import arcbook

HERE = Path(__file__).resolve().parent
SAMPLE = HERE/'examples/workshop.dxf'


def pairs(items):
    return ''.join(f'{code}\n{value}\n' for code, value in items).encode('ascii')


def drawing(points, *, closed=True, extra=(), handle='AB'):
    records = [(0, 'SECTION'), (2, 'ENTITIES'), (0, 'LWPOLYLINE'), (5, handle),
               (90, len(points)), (70, int(closed)), *extra]
    for x, y, b in points:
        records.extend([(10,x),(20,y),(42,b)])
    records.extend([(0,'ENDSEC'),(0,'EOF')])
    return pairs(records)


def first(points, **kwargs):
    return arcbook.report(drawing(points, **kwargs))['entities'][0]


class ArcbookTest(unittest.TestCase):
    def test_capsule_and_signed_ring(self):
        doc = arcbook.report(SAMPLE.read_bytes())
        cap, trim, ring, slope = doc['entities']
        self.assertEqual(doc['drawing_unit'], 'mm')
        self.assertAlmostEqual(cap['length'], 60+10*math.pi)
        self.assertAlmostEqual(cap['signed_area'], 300+25*math.pi)
        self.assertAlmostEqual(ring['signed_area'], -25*math.pi)
        self.assertEqual(slope['extrusion'], [0,.6,.8])
        self.assertAlmostEqual(slope['signed_area'], 25*math.pi/4)

    def test_quarter_sweep_and_inactive_last_bulge(self):
        for sign in (-1,1):
            p = first([(1,0,sign*math.tan(math.pi/8)),(0,sign,999)], closed=False)
            s, = p['segments']
            self.assertIsNone(p['signed_area'])
            self.assertAlmostEqual(s['sweep_radians'], sign*math.pi/2)
            self.assertAlmostEqual(s['arc_area'], sign*(math.pi/4-.5))
            self.assertAlmostEqual(s['radius'], 1)
            for x in s['center_ocs']:
                self.assertAlmostEqual(x,0)
            self.assertAlmostEqual(p['length'],math.pi/2)

    def test_major_sweeps_have_correct_centers_and_length(self):
        for sign in (-1,1):
            s, = first([(1,0,sign*math.tan(3*math.pi/8)),(0,-sign,0)], closed=False)['segments']
            self.assertAlmostEqual(s['sweep_radians'], sign*3*math.pi/2)
            self.assertAlmostEqual(s['arc_area'], sign*(3*math.pi/4+.5))
            self.assertAlmostEqual(s['length'],3*math.pi/2)
            self.assertAlmostEqual(math.hypot(*s['center_ocs']),0)

    def test_translation_and_winding(self):
        offset=1e14
        for reverse in (False,True):
            triangle=[(offset,offset,0),(offset+8,offset,0),(offset,offset+3,0)]
            if reverse:
                triangle.reverse()
            p=first(triangle)
            self.assertEqual(p['signed_area'], -12 if reverse else 12)
            self.assertEqual(sum(s['area_contribution'] for s in p['segments']), p['signed_area'])
        bow = first([(0,0,0),(1,1,0),(0,1,0),(1,0,0)])
        self.assertEqual(bow['signed_area'],0)

    def test_repeated_start_and_coincident_straights_keep_provenance(self):
        p = first([(0,0,0),(4,0,0),(4,3,0),('0.0','-0e20',0)])
        self.assertEqual((p['length'],p['signed_area']), (12,6))
        last = p['segments'][-1]
        self.assertEqual((last['kind'],last['length'],last['area_contribution']), ('point',0,0))
        self.assertGreater(last['vertex_lines'][0],last['vertex_lines'][1])
        repeated = first([(4,0,0),('4.00',0,0),(5,0,0)], closed=False)
        self.assertEqual([s['kind'] for s in repeated['segments']],['point','line'])
        with self.assertRaisesRegex(arcbook.DrawingError,'nonzero bulge'):
            first([(0,0,0),(4,0,0),(0,0,0.5)])
        with self.assertRaisesRegex(arcbook.DrawingError,'distinct source vertices'):
            first([('10000000000000000',0,0),('10000000000000001',0,0)])

    def test_tiny_bulge_signed_lens(self):
        for b in (1e-30,-1e-20,1e-8,-1e-6):
            p = first([(0,0,b),(1,0,0)])
            self.assertTrue(math.isclose(p['signed_area'],b/3,rel_tol=1e-12))
            self.assertTrue(math.isclose(p['length'],2,rel_tol=1e-12))

    def test_handles_provenance_and_filter(self):
        data=SAMPLE.read_bytes()
        p, = arcbook.report(data,'34')['entities']
        self.assertEqual(p['layer'],'TRIM')
        self.assertEqual(data.splitlines()[p['source_line']], b'LWPOLYLINE')
        for s in p['segments']:
            for ln in s['vertex_lines']:
                self.assertEqual(data.splitlines()[ln-1].strip(), b'10')
        with self.assertRaisesRegex(arcbook.DrawingError,'not found'):
            arcbook.report(data,'FEFF')

    def test_ignores_blocks_and_control_groups(self):
        entity=drawing([(0,0,0),(1,1,0)],extra=[(102,'{TEST'),(5,'FF'),(10,'splinter'),(102,'}')])
        other=pairs([(0,'SECTION'),(2,'BLOCKS'),(0,'LWPOLYLINE'),(5,'AB'),(0,'ENDSEC')])
        p, = arcbook.report(other+entity)['entities']
        self.assertEqual(p['handle'],'AB')
        self.assertEqual(p['vertex_count'],2)

    def test_exact_skinny_triangle_and_full_turn_gap(self):
        p = first([(0,0,0),(10**8,10**8+1,0),(10**8+1,10**8+2,0)])
        self.assertEqual(p['signed_area'],-0.5)
        for sign in (-1,1):
            s, = first([(0,0,sign*1e60),(1,0,0)], closed=False)['segments']
            self.assertEqual(s['arc_class'],'major')
            self.assertAlmostEqual(s['sweep_radians'],sign*math.tau)
            self.assertTrue(math.isclose(s['major_gap_radians'],4e-60))

    def test_world_axes_and_csv(self):
        doc = arcbook.report(SAMPLE.read_bytes(), '36')
        arc = doc['entities'][0]['segments'][0]
        for actual,expected in zip(arc['start_wcs'],(-100,1.8,2.4)):
            self.assertAlmostEqual(actual,expected)
        for actual,expected in zip(arc['center_wcs'],(-100,-2.2,5.4)):
            self.assertAlmostEqual(actual,expected)
        out = io.StringIO()
        arcbook.write_csv(doc,out)
        rows = list(csv.DictReader(io.StringIO(out.getvalue())))
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[0]['arc_class'],'minor')
        self.assertEqual(rows[0]['center_z_wcs'],'5.4')
        self.assertEqual(rows[-1]['center_x_wcs'],'')
        self.assertEqual(rows[0]['source_sha256'],doc['source_sha256'])

    def test_headers_and_limits(self):
        from unittest.mock import patch
        data = drawing([(0,0,0),(1,0,0)])
        for header in [[(9,'$INSUNITS')],[(9,'$DWGCODEPAGE'),(3,'base64_codec')]]:
            wrapped = pairs([(0,'SECTION'),(2,'HEADER'),*header,(0,'ENDSEC')])+data
            with self.assertRaises(arcbook.DrawingError):
                arcbook.report(wrapped)
        with patch.object(arcbook,'MAX_VERTICES',1), self.assertRaisesRegex(arcbook.DrawingError,'vertex limit'):
            arcbook.report(data)
        with patch.object(arcbook,'MAX_PAIRS',4), self.assertRaisesRegex(arcbook.DrawingError,'pair limit'):
            arcbook.report(data)

    def test_input_rejections(self):
        data=drawing([(0,0,0),(1,1,1)])
        fixtures=[data.replace(b'90\n2',b'90\n3'),data.replace(b'20\n0\n',b''),
                  data.replace(b'42\n1',b'42\nnan'),data.replace(b'10\n1',b'10\n1e-999'),
                  data.replace(b'10\n1',b'10\n1e100'),data[:-7],data+b'0\nEOF\n',data+b'9',
                  drawing([(1,1,1),(1,1,0)]),drawing([(1,1,0),(2,1,0)],extra=[(210,0),(220,0),(230,0)])]
        for f in fixtures:
            with self.subTest(f=f),self.assertRaises(arcbook.DrawingError):
                arcbook.report(f)

    def test_cli_success_and_atomic_stdoutput_on_error(self):
        exe=[sys.executable,'-B',str(HERE/'arcbook.py')]
        ok=subprocess.run([*exe,str(SAMPLE),'--handle','35'],capture_output=True)
        self.assertEqual(ok.returncode,0,ok.stderr)
        self.assertEqual(json.loads(ok.stdout)['entities'][0]['handle'],'35')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'fault.dxf'
            path.write_bytes(SAMPLE.read_bytes()[:-7])
            bad=subprocess.run([*exe,str(path)],capture_output=True)
        self.assertEqual(bad.returncode,2)
        self.assertFalse(bad.stdout)


if __name__ == '__main__':
    unittest.main()
