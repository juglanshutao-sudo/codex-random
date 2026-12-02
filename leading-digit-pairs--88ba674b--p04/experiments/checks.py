"""Checks for mathematical invariants, CLI failure paths, saved cases and permuted data."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pairs import core, count_pairs, leading_digit, predictions, run


class Workflow(unittest.TestCase):
    def test_rotation_margins_and_contact(self):
        for base in (2, 3, 9, 12, 20, 37, 99, 999, 10**18-1):
            rotation, product = predictions(base)
            for i in range(9):
                self.assertAlmostEqual(sum(rotation[9*i:9*i+9]), sum(product[9*i:9*i+9]))
                self.assertAlmostEqual(sum(rotation[i::9]), sum(product[i::9]))
        self.assertEqual([j for j,x in enumerate(predictions(2)[0][:9],1) if x], [2,3])
        self.assertGreater(predictions(10**18-1)[0][8], 0)

    def test_exponents_and_decimal_shifts(self):
        for b, n in [(999999, 320), (12, 72), (9, 111), (91, 80), (243, 91)]:
            self.assertEqual(leading_digit(core(b), n), int(str(b**n)[0]))
        n = 10**18
        for a in (2, 3, 999):
            from decimal import Decimal, localcontext
            with localcontext() as context:
                context.prec = 80
                x = Decimal(n) * Decimal(a).log10()
                d = int(Decimal(10) ** (x - int(x)))
            self.assertEqual(leading_digit(core(10*a), n), d)

    def test_fixed_margins_null_exactly(self):
        result = run(2, 0, 5, 11, 3)
        digits = list(map(int, result['digits']))
        tables = [count_pairs(p) for p in itertools.permutations(digits)]
        model = [p for row in result['permutation_expectation'] for p in row]
        for col, pred in enumerate(model):
            self.assertAlmostEqual(sum(t[col] for t in tables) / (4*len(tables)), pred)

    def test_missing_vs_impossible(self):
        r = run(999, 0, 10, 8, 1)
        self.assertTrue(r['missing_possible'])
        self.assertTrue(r['forbidden'])
        self.assertFalse(set(map(tuple, r['missing_possible'])) & set(map(tuple, r['forbidden'])))

    def test_replay_and_cli_validation(self):
        with tempfile.TemporaryDirectory() as work:
            file = Path(work) / 'case.json'
            cmd = [sys.executable, str(ROOT/'pairs.py'), '--base','3','--start','87','--length','28',
                   '--seed','14','--shuffles','13','--out',str(file)]
            p = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(json.loads(file.read_text()), run(3,87,28,14,13))
            self.assertIn('相邻对 27', p.stdout)
            for args in [['--length','1'],['--base','0'],['--start','-1'],['--shuffles','0'],
                         ['--out',work]]:
                p = subprocess.run([sys.executable, str(ROOT/'pairs.py'),'--length','2',
                                    '--shuffles','1',*args], capture_output=True)
                self.assertEqual(p.returncode, 2)
                self.assertNotIn(b'Traceback', p.stderr)

    def test_saved_raw_cases(self):
        for a,n in itertools.product((2,3,10),(100,1000,10000)):
            r = json.loads((ROOT / 'data' / f'a{a}-n{n}.json').read_text())
            digits = list(map(int,r['digits']))
            self.assertEqual(r['digit_counts'], [digits.count(d) for d in range(1,10)])
            self.assertEqual([v for row in r['observed'] for v in row], count_pairs(digits))
            self.assertEqual(len(r['shuffles']), 200)
            for rep in r['shuffles']:
                counts = rep['counts_row_major']
                self.assertEqual(sum(counts), n-1)
                row_diffs = [h - sum(counts[i*9:i*9+9]) for i,h in enumerate(r['digit_counts'])]
                col_diffs = [h - sum(counts[i::9]) for i,h in enumerate(r['digit_counts'])]
                self.assertEqual(sorted(row_diffs), [0]*8+[1])
                self.assertEqual(sorted(col_diffs), [0]*8+[1])


if __name__ == '__main__':
    unittest.main(verbosity=2)
