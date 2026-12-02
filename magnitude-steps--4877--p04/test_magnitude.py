import csv
import io
import json
import math
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

from inference import estimates, interval, LOG10, LR95
from magnitude_steps import analyze, read_bins

ROOT = Path(__file__).resolve().parent


class InferenceTests(unittest.TestCase):
    def test_rank_likelihood_and_profile(self):
        # Independent eventwise PMF and the two LR crossings.
        ks = [0, 0, 1, 5, 2]
        width = 0.2
        def log_pmf(b):
            q = 10**(-b*width)
            return sum(math.log((1-q)*q**k) for k in ks)

        b = estimates(len(ks), sum(ks), width)[0]
        self.assertGreater(log_pmf(b), log_pmf(b*1.01))
        self.assertGreater(log_pmf(b), log_pmf(b*0.99))
        for endpoint in interval(len(ks), sum(ks), width):
            self.assertAlmostEqual(2*(log_pmf(b)-log_pmf(endpoint)), LR95)

    def test_boundary_mle(self):
        n, width = 23, 0.1
        geo, naive, half = estimates(n, 0, width)
        self.assertTrue(math.isinf(geo) and math.isinf(naive))
        self.assertAlmostEqual(half, 2/(width*LOG10))
        lo, hi = interval(n, 0, width)
        self.assertTrue(math.isinf(hi))
        self.assertAlmostEqual(-2*n*math.log(1 - 10**(-lo*width)), LR95)

    def test_counts_and_cut_rebasing(self):
        width, first = Fraction(1, 10), Fraction(2)
        hist = read_bins(io.StringIO("mag,count\n1.9,9\n2.0,2\n2.1,3\n2.4,1\n"), width, first)
        report = analyze(hist, width, first, [0,1,4,5])
        self.assertEqual(report['total'], 15)
        self.assertEqual([(r['n'],r['sum_steps']) for r in report['results']], [(6,7),(4,3),(1,0),(0,0)])
        self.assertEqual([r['status'] for r in report['results']], ['ok','ok','all_at_cut','empty'])
        json.dumps(report, allow_nan=False)

    def test_bad_inputs(self):
        for text in ('mag\n2.04\n','mag\nNaN\n','mag\nInfinity\n',
                     'mag,count\n2.0,-1\n','value\n2.0\n','mag,mag\n2.0,2.0\n',
                     'mag,count\n2.0\n','mag\n2,1\n'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                read_bins(io.StringIO(text), Fraction(1,10), Fraction(2))

    def test_actual_command_with_real_catalog(self):
        run = subprocess.run([sys.executable,'-B',str(ROOT/'magnitude_steps.py'),
                              str(ROOT/'examples/ridgecrest-ml.csv'),'--width','.01',
                              '--first-center','2','--cut','0','20','40','--json'],
                             capture_output=True, text=True, check=True)
        result = json.loads(run.stdout)
        self.assertEqual(result['total'], 220)
        self.assertEqual([r['n'] for r in result['results']], [220,220,217])
        self.assertAlmostEqual(result['results'][0]['geometric'], 0.3732, places=4)

    def test_aggregate_evidence(self):
        with (ROOT/'evidence/catalog-statistics.csv').open(newline='') as f:
            coarse = [r for r in csv.DictReader(f) if r['scenario']=='complete' and r['width']=='0.5']
        self.assertEqual(len(coarse), 2000)
        cover = sum(float(r['lr_low']) <= 1 <= float(r['lr_high']) for r in coarse)
        saved = json.loads((ROOT/'evidence/study.json').read_text())
        self.assertEqual(cover/2000, saved['groups'][2]['coverage'])
        self.assertTrue(all(saved['tests'].values()))


if __name__ == '__main__':
    unittest.main()
