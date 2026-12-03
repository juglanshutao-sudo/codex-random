import csv
import gzip
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from permanent import determinant


class Study(unittest.TestCase):
    def test_gauge_enumeration_matches_full_enumeration(self):
        import permanent
        self.assertTrue(hasattr(permanent, 'score_law'))
        graph = [[1, 1, 1], [0, 1, 1], [1, 0, 1]]
        edges = [(i, j) for i, row in enumerate(graph) for j, x in enumerate(row) if x]
        full = Counter()
        for signs in itertools.product((-1, 1), repeat=len(edges)):
            m = [[0] * 3 for _ in range(3)]
            for (i, j), s in zip(edges, signs):
                m[i][j] = s
            full[determinant(m) ** 2] += 1
        rank, reduced = permanent.score_law(graph, 8)
        self.assertEqual(rank, 2)
        self.assertEqual(full, {s: c * 32 for s, c in reduced.items()})
        self.assertEqual(permanent.score_law(graph, 1), (2, None))

    def cli(self, *args):
        return subprocess.run([sys.executable, '-B', 'study.py', *map(str, args)],
                              capture_output=True, text=True)

    def test_custom_and_raw(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            folder = Path(tmp)
            matrix = folder / 'input.json'
            matrix.write_text('[[1,1],[1,1]]')
            out = folder / 'out'
            args = ['--matrix', matrix, '--budgets', '1,4', '--repeats', 7, '--out', out]
            p = self.cli(*args)
            self.assertEqual(p.returncode, 0, p.stderr)
            with gzip.open(out / 'draws.csv.gz', 'rt') as f:
                draws = list(csv.DictReader(f))
            self.assertEqual(len(draws), 28)
            with (out / 'repeats.csv').open() as f:
                repeats = list(csv.DictReader(f))
            for row in repeats:
                scores = [int(x['score']) for x in draws if x['repeat'] == row['repeat']
                          and int(x['draw']) <= int(row['budget'])]
                self.assertEqual(sum(scores), int(row['score_sum']))
            with (out / 'summary.csv').open() as f:
                summary = list(csv.DictReader(f))
            self.assertEqual([float(r['theory_all_zero']) for r in summary], [0.5, 1/16])
            self.assertEqual([float(r['theory_relative_mse']) for r in summary], [1, 0.25])
            data = (out / 'draws.csv.gz').read_bytes()
            self.assertEqual(self.cli(*args).returncode, 0)
            self.assertEqual((out / 'draws.csv.gz').read_bytes(), data)

    def test_zero_truth_and_bad_inputs(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            folder = Path(tmp)
            matrix = folder / 'input.json'
            args = ['--matrix', matrix, '--repeats', 1, '--budgets', 2, '--out', folder / 'out']
            matrix.write_text('[[0,1],[0,1]]')
            p = self.cli(*args)
            self.assertEqual(p.returncode, 0, p.stderr)
            with (folder / 'out/summary.csv').open() as f:
                row = next(csv.DictReader(f))
            self.assertEqual(row['observed_relative_mse'], '')
            self.assertEqual(float(row['observed_all_zero']), 1)
            for invalid in ['[[1,0]]', '[[1.0]]', '[[true]]', '[]', '{}', '[[2]]']:
                matrix.write_text(invalid)
                self.assertNotEqual(self.cli(*args).returncode, 0)

    def test_positive_risk_across_binary64_boundary_and_degenerate_cases(self):
        from decimal import Decimal
        from fractions import Fraction
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            folder = Path(tmp)
            fixture = folder / 'matrix.json'
            def rows(matrix, limit=12):
                fixture.write_text(json.dumps(matrix))
                result = self.cli('--matrix', fixture, '--budgets', '1074,1075', '--repeats', 1,
                                  '--exact-rank', limit, '--out', folder / 'out')
                self.assertEqual(result.returncode, 0, result.stderr)
                with (folder / 'out/summary.csv').open() as f:
                    return list(csv.DictReader(f))
            for r in rows([[1,1],[1,1]]):
                b = int(r['budget'])
                val = Decimal(r['theory_all_zero'])
                self.assertTrue(val > 0 and abs(val * 2 ** b - 1) < Decimal('1e-15'))
                self.assertEqual(Fraction(r['theory_single_p_zero']) ** b, Fraction(1, 2 ** b))
            for matrix, p in [([[1]], 0), ([[0]], 1)]:
                for r in rows(matrix):
                    self.assertEqual(Decimal(r['theory_all_zero']), p)
                    self.assertEqual(Fraction(r['theory_single_p_zero']), p)
            for r in rows([[1,1],[1,1]], 0):
                self.assertEqual((r['theory_single_p_zero'], r['theory_all_zero']), ('',''))
