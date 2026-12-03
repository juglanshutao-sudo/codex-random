"""Independent acceptance and boundary checks. Run python -B verify.py."""
import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import duct

class Model(unittest.TestCase):
    def test_design_and_frequency(self):
        for ratio in [.25,2,4,9,16]:
            p=dict(duct.DEFAULT,outlet_cm2=ratio)
            result=duct.evaluate(p)['series']
            self.assertAlmostEqual(result['direct']['design_r'],((1-ratio)/(1+ratio))**2)
            self.assertLess(result['geometric']['design_r'],1e-10)
            self.assertLess(result['geometric']['interface_error'],1e-10)
            for v in result.values():
                self.assertLess(v['energy_error'],1e-10)
            # Closed form for the geometrically matched quarter-length layer.
            q=duct.parameters(p,'geometric')
            A=(ratio-1)**2/(4*ratio)
            for x in [.13,.28,.73,1.5]:
                K=A*math.cos(math.pi*x/2)**2
                self.assertAlmostEqual(duct.scatter(q,x)[1],K/(1+K))
    def test_analytic_band(self):
        p=dict(duct.DEFAULT,outlet_cm2=4)
        b=duct.evaluate(p)['series']['geometric']['band']
        lo=2/math.pi*math.acos(math.sqrt(.05/(1-.05)*16/9))
        self.assertAlmostEqual(b['low'],lo)
        self.assertAlmostEqual(b['high'],2-lo)
    def test_edges(self):
        b=duct.evaluate(dict(duct.DEFAULT,outlet_cm2=1))['series']['geometric']['band']
        self.assertTrue(b['left_censored'] and b['right_censored'])
        self.assertEqual(b['status'],'censored')
        b=duct.evaluate(dict(duct.DEFAULT,outlet_cm2=16,length_pct=10,area_pct=10))['series']['geometric']['band']
        self.assertEqual((b['low'],b['width']),(None,0))
        b=duct.evaluate(dict(duct.DEFAULT,length_pct=20,threshold_pct=35))['series']['geometric']['band']
        self.assertFalse(b['right_censored'])
        self.assertLess(b['high'],2/1.2)
    def test_invalid(self):
        for bad in [True,None,'4',[],0,math.inf,math.nan,10**500]:
            with self.assertRaises(ValueError):duct.evaluate(dict(duct.DEFAULT,inlet_cm2=bad))
        for p in [{},dict(duct.DEFAULT,typo=1),[]]:
            with self.assertRaises(ValueError):duct.evaluate(p)
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as path:
            a,b=[Path(path)/n for n in ('a','b')]
            for inp,out in [(Path('examples/detuned.json'),a),(a/'input.json',b)]:
                subprocess.run([sys.executable,'-B','duct.py','analyze',inp,out],check=True,capture_output=True)
            for f in a.iterdir():
                self.assertEqual(f.read_bytes(),(b/f.name).read_bytes())
            with (b/'curve.csv').open() as f: rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),361)
            self.assertAlmostEqual(float(rows[180]['geometric_R_power']),.08669298484611215)
if __name__=='__main__':
    unittest.main(verbosity=2)
