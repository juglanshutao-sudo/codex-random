import csv
import itertools
import io
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from experiment import rows
from restart import (Distribution, compare, fixed_score, grid, ledger, load_pmf, luby,
                     luby_caps, schedule_score)
from v0_probe import branch


ROOT = Path(__file__).resolve().parent


class RestartTests(unittest.TestCase):
    def test_luby_prefix(self):
        prefix = [1]
        while len(prefix) < 255:
            prefix = prefix + prefix + [prefix[-1] * 2]
        self.assertEqual([luby(i) for i in range(1, 256)], prefix)

    def test_small_weighted_paths(self):
        for pmf in [[(1, F(1, 3)), (3, F(2, 3))], [(2, F(1, 2)), (4, F(1, 2))]]:
            dist = Distribution(tuple(t for t, p in pmf), tuple(itertools.accumulate(p for t, p in pmf)))
            for d, c, cut in itertools.product(range(9), range(4), range(1, 5)):
                with self.subTest(pmf=pmf, deadline=d, cost=c, cut=cut):
                    fixed = branch(pmf, [cut] * 10, d, c)
                    self.assertEqual(fixed_score(dist, d, c, cut), fixed)
                    self.assertEqual(schedule_score(dist, d, c, itertools.repeat(cut)), fixed)
                    caps = list(itertools.islice(luby_caps(cut), 10))
                    self.assertEqual(schedule_score(dist, d, c, caps), branch(pmf, caps, d, c))

    def test_clipped_setup_and_unreachable_rows(self):
        d = load_pmf(ROOT / 'examples/bimodal.csv')
        timeline = list(ledger(d, 5, 7, itertools.repeat(3)))
        self.assertEqual(timeline, [(1, 0, 3, 3, 2, F(1, 3), F(2, 3))])
        self.assertEqual(list(ledger(d, 35, 7, itertools.repeat(16))),
                         [(1, 0, 16, 16, 0, F(1), F(0))])
        self.assertEqual(compare(d, 0, 1, 4, 2), ({'never': 0, 'fixed': 0, 'luby': 0}, 0, []))

    def test_preregistered_predictions(self):
        table = list(rows())
        self.assertEqual(len(table), 660)
        bimodal = [row for row in table if row['distribution'] == 'bimodal' and row['deadline'] == 12]
        self.assertGreater(bimodal[0]['luby'], bimodal[0]['never'])
        self.assertEqual(bimodal[10]['luby'], bimodal[10]['never'])
        for row in table:
            if row['distribution'] == 'constant' or (row['distribution'] == 'geometric' and row['deadline'] < 12):
                self.assertGreaterEqual(row['never'], max(row['fixed'], row['luby']))
            if row['distribution'] == 'geometric' and row['deadline'] < 12 and row['cost'] == 0:
                self.assertEqual(len(row['winners'].split('|')), 3)

    def test_saved_grid(self):
        with (ROOT / 'evidence/grid.csv').open() as f:
            stored = list(csv.DictReader(f))
        self.assertEqual(stored, [{k: str(v) for k, v in r.items()} for r in rows()])

    def test_exact_export_beyond_4300_digits(self):
        def parse_large_integer(s):
            value = 0
            for start in range(0, len(s), 250):
                part = s[start:start + 250]
                value = value * 10**len(part) + int(part)
            return value

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'rare.csv'
            path.write_text('time,probability\n1,1/1000000\n5000,999999/1000000\n')
            cmd = [sys.executable, '-B', str(ROOT / 'restart.py'), 'scan', str(path),
                   '--deadlines', '800', '--costs', '0', '--cut', '1', '--scale', '1']
            output = subprocess.check_output(cmd, text=True)
            row, = csv.DictReader(io.StringIO(output))
            numerator, denominator = row['fixed'].split('/')
            self.assertEqual(len(denominator), 4801)
            self.assertEqual(parse_large_integer(denominator), 1000000**800)
            self.assertEqual(parse_large_integer(numerator), 1000000**800 - 999999**800)
            self.assertEqual(row['fixed'], row['fixed_oracle'])

    def test_demo_transcript(self):
        cmd = [sys.executable, '-B', str(ROOT / 'restart.py'), 'case', str(ROOT / 'examples/bimodal.csv'),
               '--deadline', '12', '--cost', '8']
        self.assertEqual(subprocess.check_output(cmd, text=True), (ROOT / 'evidence/case.txt').read_text())

    def test_bad_inputs_and_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.csv'
            for content in ['0,1', '1,-1', '1,1/0', '2,1/3', '1,1/2\n1,1/2', '1,1,2', 't,1']:
                raw = ('time,probability\n' + content + '\n').encode()
                path.write_bytes(raw)
                cmd = [sys.executable, '-B', str(ROOT / 'restart.py'), 'case', str(path), '--deadline', '6', '--cost', '1']
                result = subprocess.run(cmd, capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn(b'error:', result.stderr)
                self.assertNotIn(b'Traceback', result.stderr)
                self.assertEqual(path.read_bytes(), raw)


if __name__ == '__main__':
    unittest.main()
