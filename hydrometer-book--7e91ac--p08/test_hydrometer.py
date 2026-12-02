import csv
import io
import itertools
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

import hydrometer as h

ROOT = Path(__file__).parent
B = h.Band.reading


class BookTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cal = Path(self.tmp.name)/'cal.csv'
        self.book = Path(self.tmp.name)/'book.csv'
        self.cal.write_bytes((ROOT/'demo/calibration.csv').read_bytes())
        self.book.write_bytes((ROOT/'demo/book.csv').read_bytes())

    def run_book(self):
        return subprocess.run([sys.executable, '-B', ROOT/'hydrometer.py', self.cal, self.book],
                              capture_output=True, text=True)

    def test_published_rounding(self):
        x = h.corrected(B(F(13),0), B(F(6),0), B(F('1.04'),0))
        self.assertEqual(h.decimal(x.value,digits=5),'1.00685')
        self.assertEqual(x.low,x.high)

    def test_calibration_feasible_wcf(self):
        w = h.calibrate(self.cal)['R-A']
        self.assertEqual(w.low,F('15.5')/F('15.04'))
        self.assertEqual(w.high,F('15.7')/F('14.96'))
        self.assertLess(w.low,F('1.04'))
        self.assertGreater(w.high,F('1.04'))

    def test_contradictory_standards(self):
        with self.cal.open('a') as stream:
            stream.write('R-A,other,15.0,0.01,10,0.01\n')
        result = self.run_book()
        self.assertEqual((result.returncode,result.stdout),(2,''))
        self.assertIn('incompatible calibration', result.stderr)
        self.assertIn('other',result.stderr)

    def test_full_boxes_and_sign_change(self):
        for current in map(F,['1','4','9']):
            original, now, w = B(F(10),F('.2')), B(current,F('.5')), B(F('1.04'),F('.03'))
            sg = h.corrected(original, now, w)
            grid = itertools.product(*[(b.low,b.value,b.high) for b in (original,now,w)])
            points = [1 - F('.002349')*x/f + F('.006276')*y/f for x,y,f in grid]
            self.assertEqual((sg.low,sg.high),(min(points),max(points)))
            self.assertLessEqual(F(h.decimal(sg.low,'low')),sg.low)
            self.assertGreaterEqual(F(h.decimal(sg.high,'high')),sg.high)

    def test_complete_book(self):
        result = self.run_book()
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,(ROOT/'evidence/curves.csv').read_text())
        rows = list(csv.DictReader(io.StringIO(result.stdout)))
        self.assertEqual(len(rows),7)
        self.assertEqual([r['comparison'] for r in rows].count('unmeasured'),2)
        self.assertEqual(rows[2]['residual'],'-0.004155')
        self.assertEqual(rows[-1]['timestamp_utc'],'2026-11-13T17:00:00Z')

    def test_duplicate_instant_across_offsets(self):
        with self.book.open('a') as stream:
            stream.write('Amber-14,2026-11-04T13:00:00+01:00,R-A,fermenting,9,.1,,\n')
        self.assertIn('duplicate sampling instant',self.run_book().stderr)

    def test_schema_and_missing_initial(self):
        old = self.book.read_text()
        for bad, message in [(old.replace('original','fermenting'),'original'),
                             (old.replace(',10.8,0.1,',',NaN,0.1,'),'invalid decimal'),
                             (old.replace('1.0110,0.0005','1.0110,'),'invalid decimal'),
                             (old.replace('R-A,fermenting','R-B,fermenting'),'one calibrated meter'),
                             (old.replace('brix_err,hydro_sg','brix,hydro_sg'),'columns')]:
            with self.subTest(message=message):
                self.book.write_text(bad)
                r = self.run_book()
                self.assertEqual((r.returncode,r.stdout),(2,''))
                self.assertIn(message,r.stderr)

    def test_order_independent_and_csv_quotes(self):
        lines = self.book.read_text().replace('Amber-14','"Amber, 14"').splitlines()
        self.book.write_text('\n'.join(lines[:1]+lines[:0:-1])+'\n')
        r = self.run_book()
        self.assertEqual(r.returncode,0,r.stderr)
        rows = list(csv.DictReader(io.StringIO(r.stdout)))
        self.assertEqual(rows[0]['batch'],'Amber, 14')
        self.assertEqual(rows[2]['comparison'],'below')


if __name__=='__main__':
    unittest.main()
