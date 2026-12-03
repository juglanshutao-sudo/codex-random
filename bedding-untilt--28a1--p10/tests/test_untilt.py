import csv
import io
import math
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from untilt import angular_distance, direction, rotate, vector
from audit_examples import audit


class Geometry(unittest.TestCase):
    def test_bedding_axes(self):
        for az in (0, 40, 90, 270, 359.999):
            for dip in (0, 20, 73, 90):
                strike = vector(az-90, 0)
                self.assertLess(angular_distance(rotate(strike, az, dip), strike), 1e-12)
                self.assertLess(angular_distance(rotate(vector(az, dip), az, dip), vector(az, 0)), 1e-12)

    def test_rotation_is_rigid(self):
        for d in range(0,360,17):
            for i in range(-90,91,15):
                v = vector(d,i)
                z = rotate(v,350,37)
                self.assertAlmostEqual(math.hypot(*z), 1)
                self.assertLess(angular_distance(rotate(z,350,-37),v), 1e-12)

    def test_means_and_vertical(self):
        def combine(left, right):
            return direction(tuple(a+b for a,b in zip(left,right)), 2)
        dec, inc, r, status = combine(vector(359,0), vector(1,0))
        self.assertEqual((float(dec), float(inc), status), (0, 0, 'ok'))
        self.assertAlmostEqual(float(r), 2*math.cos(math.radians(1)))
        self.assertEqual(combine(vector(0,0), vector(180,0)), ('', '', '0', 'cancelled'))
        self.assertEqual(combine(vector(90,45), vector(270,45))[:2], ('', '90'))
        self.assertEqual(direction(vector(266,-90))[3], 'vertical')
        self.assertEqual(direction(vector(266,-89.9999))[3], 'ok')

    def test_published_tables(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()) as stream:
            audit(Path(d))
        result = stream.getvalue()
        self.assertIn('rows=80 at_half_of_last_digit=80', result)
        self.assertEqual(result.count(',match'), 4)
        self.assertEqual(result.count(',inspect'), 2)
        for site in ('jm009', 'jm021'):
            self.assertRegex(result, site+r',[^\n]*,inspect')


class Command(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.beds = self.root/'beds.csv'
        self.beds.write_text('site,dip_direction,dip\n01,20,0\n02,25,0\n')
        self.dirs = self.root/'dirs.csv'
        self.dirs.write_text('sample,site,geo_dec,geo_inc\r\n"a,b",01,359,0\r\nc,01,1,0\r\n', encoding='utf-8-sig')
        self.out = self.root/'out'

    def launch(self):
        return subprocess.run([sys.executable, '-B', str(ROOT/'untilt.py'), str(self.dirs),
                               str(self.beds), str(self.out)], capture_output=True, text=True)

    def test_normal_and_repeat(self):
        result = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('02', result.stderr)
        with (self.out/'samples.csv').open() as f:
            self.assertEqual(next(csv.DictReader(f))['sample'], 'a,b')
        with (self.out/'stations.csv').open() as f:
            station = next(csv.DictReader(f))
        self.assertEqual((station['site'], station['n'], float(station['geo_dec'])), ('01','2',0))
        guard = self.out/'samples.csv'
        old = guard.read_bytes()
        self.assertEqual(self.launch().returncode, 2)
        self.assertEqual(guard.read_bytes(), old)

    def test_input_faults(self):
        for bad in ('', 'x,missing,0,0', 'x,01,NaN,0', 'x,01,inf,0', 'x,01,0,91',
                    'x,01,-1,0', 'x,01,0,0\nx,01,40,50', 'x,01,,,1', ',01,10,40'):
            with self.subTest(bad=bad):
                self.dirs.write_text('sample,site,geo_dec,geo_inc\n'+bad+'\n')
                self.assertEqual(self.launch().returncode, 2)
                self.assertFalse(self.out.exists())

    def test_bedding_faults(self):
        for body in ('01,20,91', '01,20,-5', '01,361,30', '01,20,20\n01,20,20', '01,,10'):
            with self.subTest(body=body):
                self.beds.write_text('site,dip_direction,dip\n'+body+'\n')
                self.assertEqual(self.launch().returncode, 2)
                self.assertFalse(self.out.exists())
        self.beds.write_text('site,strike,dip\n01,20,20\n')
        self.assertEqual(self.launch().returncode, 2)

    def test_cancelled_and_vertical_files(self):
        self.dirs.write_text('sample,site,geo_dec,geo_inc\na,01,0,0\nb,01,180,0\nc,02,360,90\n')
        self.assertEqual(self.launch().returncode, 0)
        with (self.out/'stations.csv').open() as f:
            first, second = csv.DictReader(f)
        self.assertEqual((first['strat_dec'], first['mean_shift_deg'], first['geo_status']), ('','','cancelled'))
        self.assertEqual((second['geo_dec'], second['geo_inc'], second['strat_status']), ('','90','vertical'))


if __name__ == '__main__':
    unittest.main()
