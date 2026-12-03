import csv
import itertools
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from fractions import Fraction as F
from pathlib import Path


class Calibration(unittest.TestCase):
    def test_four_cycle_precision_and_tail_from_raw(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            out = Path(tmp) / 'calibration.csv'
            p = subprocess.run([sys.executable, '-B', 'calibrate.py', '--run', 'evidence/v1',
                                '--out', out], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            with out.open() as f:
                results = list(csv.DictReader(f))
            self.assertEqual(len(results),32)
            row = next(r for r in results if r['case']=='cycle-2-2-2-2' and r['budget']=='16')
            from math import comb, sqrt
            tail = 1 - F(comb(16,1)*15**15,16**16)
            self.assertAlmostEqual(float(row['theory_tail']),float(tail))
            self.assertAlmostEqual(float(row['theory_mse_se']),sqrt(F(4845,2048*96)))
            self.assertEqual(row['observed_tail_count'], '59')
            self.assertAlmostEqual(float(row['mse_z']), -0.8626, places=2)
            self.assertTrue(all(r['theory_tail']=='' for r in results if r['truth']=='0'))

    def test_arbitrary_law_and_exact_tolerance_boundary(self):
        from importlib.util import find_spec
        self.assertIsNotNone(find_spec('calibrate'))
        from calibrate import tail_chance
        seq = (0, 4, 4, 16)
        law = Counter(seq)
        for b in (1,2,3):
            for tol in (F(0), F(1,3), F(1), F(5,3)):
                values = list(itertools.product(seq, repeat=b))
                p = F(sum(abs(sum(v)-6*b)>tol*6*b for v in values), len(values))
                self.assertEqual(tail_chance(law,b,6,tol,100),p)
        self.assertIsNone(tail_chance(law,10,6,F(1,4),1))
        self.assertEqual(tail_chance({1:1},200,1,F(0),1),0)
