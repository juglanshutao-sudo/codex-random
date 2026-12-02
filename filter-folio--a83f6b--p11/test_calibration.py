"""Public calibration and held-out controls, including a failed physical model."""
import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent


class CalibrationTests(unittest.TestCase):
    def test_readings_to_portable_project(self):
        def cli(*args):
            return subprocess.run([sys.executable,'-B',str(ROOT/'folio.py'),*map(str,args)],
                                  capture_output=True,text=True)
        with TemporaryDirectory() as td:
            base=Path(td)
            sheet=ROOT/'examples/simulated-patches.csv'
            args=['calibrate',ROOT/'examples/tide',sheet,base/'custom',
                  '--kind','simulated','--source','fixture / known response']
            calibrated=cli(*args)
            self.assertEqual(calibrated.returncode,0,calibrated.stderr)
            diag=json.loads((base/'custom/calibration.json').read_text())
            self.assertEqual(diag['status'],'accepted')
            self.assertAlmostEqual(diag['filters'][0]['row'][0],.84,places=9)
            self.assertEqual(len(diag['held_out']),4)
            proof=cli('render',base/'custom',base/'output')
            self.assertEqual(proof.returncode,0,proof.stderr)
            with sheet.open() as f:
                rows=list(csv.DictReader(f))
            next(r for r in rows if r['patch']=='white')['red_reading']='150'
            with (base/'bad.csv').open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)
            args[2]=base/'bad.csv'
            args[3]=base/'rejected'
            rejected=cli(*args)
            self.assertNotEqual(rejected.returncode,0)
            self.assertIn('white',rejected.stderr)
            diag=json.loads((base/'rejected/calibration.json').read_text())
            self.assertEqual(diag['status'],'rejected')
            self.assertFalse((base/'rejected/folio.json').exists())
            self.assertEqual((base/'rejected/readings.csv').read_bytes(),(base/'bad.csv').read_bytes())

    def test_chart_has_exact_pixels_and_blank_measurements(self):
        from PIL import Image
        with TemporaryDirectory() as temp:
            folder=Path(temp)/'chart'
            run=subprocess.run([sys.executable,'-B',str(ROOT/'folio.py'),'chart',str(folder)],
                               capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stderr)
            with (folder/'readings.csv').open() as f:
                patches=list(csv.DictReader(f))
            self.assertEqual(len(patches),8)
            for patch in patches:
                with Image.open(folder/(patch['patch']+'.png')) as chart:
                    self.assertEqual(chart.getpixel((320,180)),tuple(int(patch[c]) for c in 'RGB'))
                    self.assertEqual(chart.getpixel((0,0)),(0,0,0))
                self.assertEqual(patch['red_reading'],'')
                self.assertEqual(patch['cyan_reading'],'')
