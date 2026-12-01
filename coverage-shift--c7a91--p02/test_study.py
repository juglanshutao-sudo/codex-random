import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np

from conformal import ordinary, radii
from study import decision, simulate

BASE = Path(__file__).resolve().parent


class StudyTests(unittest.TestCase):
    def test_unity_matches_classical_for_many_sample_sizes(self):
        rng = np.random.default_rng(80)
        for n in range(1, 81):
            scores = rng.uniform(size=n)
            for level in (0.5, 0.75, 0.9):
                np.testing.assert_equal(radii(scores, np.ones(n), [1, 1], level), ordinary(scores, level))

    def test_invalid_weights_and_shapes(self):
        for args in [([1], [0], [1]), ([1], [1], [-1]), ([1], [], [1]),
                     ([-1], [1], [1]), ([np.nan], [1], [1]), ([1], [1], [])]:
            with self.assertRaises(ValueError):
                radii(*args)

    def test_dominant_test_mass_gives_entire_line(self):
        records, sample = simulate(2, 0, 1, 4, 0)
        for method in ('plain', 'weighted'):
            self.assertEqual(records[f'{method}_covered'], 4)
            self.assertEqual(records[f'{method}_finite'], 0)
            self.assertIsNone(records[f'{method}_median_finite_width'])
            self.assertTrue(np.isinf(sample[f'{method}_radius']).all())

    def test_invariants_order_scale_and_monotonicity(self):
        scores = [1, 2, 3, 4, 5]
        weights, test = np.array([6, 7, 8, 9, 2]), np.array([1, 2, 4, 9, 12])
        result = radii(scores, weights, test, 0.75)
        np.testing.assert_array_equal(result, radii(scores[::-1], weights[::-1], test, .75))
        np.testing.assert_array_equal(result, radii(scores, 10 * weights, 10 * test, .75))
        self.assertTrue(np.all(result[:-1] <= result[1:]))

    def test_bootstrap_preserves_pairs_and_contradiction(self):
        rows = [dict(targets=10, weighted_covered=k, plain_covered=k, weighted_finite=10) for k in (1, 3, 8)]
        answer = decision(rows, 100, 9)
        self.assertEqual(answer['metrics']['gain']['lower'], 0)
        self.assertEqual(answer['metrics']['gain']['upper'], 0)
        self.assertEqual(answer['classification'], 'contradicted')

    def test_independent_replay_matches_shipped_row_and_sample(self):
        with (BASE / 'evidence/study/blocks.csv').open() as stream:
            shipped = next(r for r in csv.DictReader(stream) if r['shift']=='1.0' and r['block']=='0')
        row, sample = simulate(71439, 0, 256, 512, 1.)
        self.assertEqual({k: str(v) for k, v in row.items()}, shipped)
        np.testing.assert_allclose(np.abs(sample['y'] - sample['x']), sample['residual'])
        self.assertEqual(sum(row[f'q{i}_weighted_hit'] for i in range(1, 5)), row['weighted_covered'])

    def test_cli_is_replayable_and_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'study'
            command = [sys.executable, '-B', str(BASE/'study.py'), 'run', '--n-cal', '1',
                       '--n-target', '1', '--blocks', '2', '--bootstrap', '10', '--shifts', '0', '--out', str(out)]
            warm = subprocess.run(command, capture_output=True)
            self.assertEqual(warm.returncode, 0, warm.stderr)
            report = json.loads((out/'report.json').read_bytes())
            self.assertEqual(report['mode'], 'exploratory')
            self.assertIsNone(report['results'][0]['plain']['median_finite_width'])
            self.assertIsNone(report['at_shift_one'])
            again = subprocess.run(command, capture_output=True)
            self.assertNotEqual(again.returncode, 0)
            self.assertIn(b'already exists', again.stderr)
            command[command.index('--shifts')+1] = 'nan'
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)


if __name__ == '__main__':
    unittest.main()
