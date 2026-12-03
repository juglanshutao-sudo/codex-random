import gzip
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from crosscheck import inspect, HeaderError, json_safe
from scripts.make_samples import build, DEFAULT


class Geometry(unittest.TestCase):
    def check(self, **changes):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'case.nii'
            f.write_bytes(build(dict(DEFAULT,**changes)))
            return inspect(f)

    def test_translation_and_endian_units(self):
        for f in ('shift-3-4.nii','shift-be-microns.nii.gz'):
            r=inspect(ROOT/'samples'/f,(2,2,1))
            self.assertEqual(r['maximum']['distance_mm'],5)
            self.assertEqual(len(r['corners']),8)
            self.assertEqual(r['corners'][-1]['ijk'],[3,2,1])
            self.assertEqual(r['selected']['distance_mm'],5)
        self.assertEqual(r['fields']['endian'],'big')
        self.assertTrue(r['fields']['compressed'])

    def test_flip(self):
        r=self.check(pixdim=[-1,2,3,4])
        self.assertEqual(r['qform']['handedness'],'left')
        self.assertTrue(r['opposite_handedness'])
        self.assertEqual(r['corners'][-1]['q'][2],-4)

    def test_code_and_units(self):
        for code in (0,23,-1):
            r=self.check(qform_code=code)
            self.assertIsNone(r['maximum'])
            self.assertIsNotNone(r['corners'][0]['s'])
            self.assertIsNone(r['corners'][0]['q'])
        self.assertEqual(self.check(sform_code=4)['relation'],'different_codes')
        r=self.check(xyzt_units=8)
        self.assertIsNone(r['maximum'])
        self.assertEqual(r['corners'][-1]['q'],[6,6,4])
        self.assertEqual(self.check(pixdim=[0,2,3,4])['qform']['handedness'],'right')

    def test_defective_forms(self):
        for changes in [dict(srow=[[1,0,0,0],[0,1,0,0],[0,1,0,0]]),
                        dict(srow=[[float('nan'),0,0,0],[0,1,0,0],[0,0,1,0]])]:
            r=self.check(**changes)
            self.assertEqual(r['sform']['state'],'invalid')
            self.assertEqual(r['qform']['state'],'active')
            json.dumps(json_safe(r),allow_nan=False)
        for changes in [dict(quatern_bcd=[2,0,0]),dict(pixdim=[2,2,3,4]),dict(pixdim=[1,0,3,4])]:
            self.assertEqual(self.check(**changes)['qform']['state'],'invalid')

    def test_half_turn_threshold_from_stored_float32(self):
        valid = self.check(dim=[8,129,9], pixdim=[1,1,1,1],
                           quatern_bcd=[0.9999997615814209,0.0003450175281614065,0])
        corner = next(pt for pt in valid['corners'] if pt['ijk']==[0,128,0])
        self.assertAlmostEqual(corner['q'][2],0.153129912,places=8)
        invalid = self.check(quatern_bcd=[1,0.0005981638678349555,0])
        self.assertEqual(invalid['qform']['state'],'invalid')
        self.assertEqual(invalid['sform']['state'],'active')

    def test_oblique_initializer(self):
        r=self.check(quatern_bcd=[0,0,0.70710678],qoffset=[-4,2,1])
        for observed,expected in zip(r['corners'][-1]['q'],[-10,8,5]):
            self.assertAlmostEqual(observed,expected,places=5)

    def test_bad_input_and_cli(self):
        good=build(DEFAULT)
        bad=bytearray(good); bad[344:348]=b'ni1\0'
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'file'
            for data in (bytes(bad), good[:60], b'BAD!'+good[4:]):
                f.write_bytes(data)
                with self.assertRaises(HeaderError): inspect(f)
            f.write_bytes(good)
            with self.assertRaises(HeaderError): inspect(f,(4,0,0))
            f.write_bytes(b'\x1f\x8b123')
            res=subprocess.run([sys.executable,str(ROOT/'crosscheck.py'),str(f)],capture_output=True)
            self.assertEqual(res.returncode,2)
            self.assertNotIn(b'Traceback',res.stderr)

    def test_signed_basis_decomposition(self):
        r=inspect(ROOT/'samples/shear-and-shift.nii',(3,2,1))
        terms=r['selected']['displacement']
        self.assertEqual(terms['origin'],[-1,0,2])
        self.assertEqual(terms['axes'],[[0,0,0],[1,2,0],[0,-1,0]])
        self.assertEqual(terms['total'],[0,1,2])
        for point in [r['maximum'],r['selected']]:
            delta=[s-q for q,s in zip(point['q'],point['s'])]
            self.assertEqual(point['displacement']['total'],delta)
        self.assertEqual(inspect(ROOT/'samples/shift-be-microns.nii.gz')['maximum']
                         ['displacement']['origin'],[3000,4000,0])

    def test_shared_large_origin(self):
        origin = 2**54
        report = self.check(dim=[2,2,2], pixdim=[1,1,1,1], qoffset=[origin,0,0],
                            srow=[[2,0,0,origin], [0,1,0,0], [0,0,1,0]])
        self.assertEqual(report['maximum']['ijk'], [1,0,0])
        for point in report['corners']:
            self.assertEqual(point['distance_mm'], point['ijk'][0])

    def test_real_oracles(self):
        r=inspect(ROOT/'samples/example4d-geometry.nii.gz')
        self.assertAlmostEqual(r['maximum']['distance_mm'],5.501434068792254e-6,places=10)
        self.assertEqual(r['shape'],[128,96,24,2])
        dump=(ROOT/'evidence/V1-fslhd.txt').read_text().splitlines()
        for key,prefix in [('qform','qto_xyz:'),('sform','sto_xyz:')]:
            rows=[list(map(float,line.split()[1:])) for line in dump if line.startswith(prefix)]
            self.assertEqual(len(rows),4)
            for observed,expected in zip(r[key]['matrix'],rows):
                for a,b in zip(observed,expected): self.assertLess(abs(a-b),0.000001)


if __name__=='__main__':
    unittest.main()
