"""Regression for individually corrupted certificate fields and experiment-build failure."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src import voyages
from certificate import verify, CertificateError


class CorruptedCertificate(unittest.TestCase):
    data=json.loads((ROOT/'examples/three-square.json').read_text())

    def test_each_field(self):
        mutations=[
            ('time','0'),('kind','vertex'),('segments.0.from',['0','0']),('segments.1.t0','0'),
            ('segments.0.t1','8'),('segments.0.next_sheet',None),('segments.0.sheet',2),
            ('segments.2.to',['1','0']),('segments.0.edge','L'),('segments.6.next_sheet',None),
            ('vertex',{'sheet':1})
        ]
        for path, replacement in mutations:
            with self.subTest(path=path):
                cert=voyages.solve(self.data)
                keys=path.split('.')
                obj=cert
                for k in keys[:-1]: obj=obj[int(k) if k.isdigit() else k]
                obj[keys[-1]]=replacement
                with self.assertRaisesRegex(CertificateError,'input='):
                    verify(self.data,cert)
        corner=dict(self.data,y='1/2')
        for field,value in [('sheet',2),('corner','SW'),('class',9)]:
            cert=voyages.solve(corner)
            cert['vertex'][field]=value
            with self.assertRaisesRegex(CertificateError,'vertex'):
                verify(corner,cert)

    def test_experiment_rejects_review_fault_on_first_row(self):
        original=voyages.solve
        def corrupt(data):
            cert=original(data)
            cert['time']='0'
            for seg in cert['segments']:
                seg.update({'from':['0','0'], 'next_sheet':None})
            return cert
        out=io.StringIO()
        with patch.object(voyages,'solve',corrupt), contextlib.redirect_stdout(out):
            with self.assertRaisesRegex(CertificateError,'time:'):
                runpy.run_path(str(ROOT/'tests/experiment.py'),run_name='__main__')
        self.assertEqual(len(out.getvalue().splitlines()),1)

if __name__=='__main__':
    unittest.main(verbosity=2)
