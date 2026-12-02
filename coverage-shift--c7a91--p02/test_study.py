import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np

from conformal import ordinary, radii
from study import decision, simulate, subgroup_gain

BASE = Path(__file__).resolve().parent


class StudyTests(unittest.TestCase):
    def test_unity_matches_classical_for_many_sample_sizes(self):
        rng = np.random.default_rng(80)
        for n in range(1, 81):
            scores = rng.uniform(size=n)
            for level in (0.5, 0.75, 0.9):
                np.testing.assert_equal(radii(scores, np.ones(n), [1, 1], level), ordinary(scores, level))

    def test_common_scaled_weight_boundaries(self):
        for n, scale, expected in [(9, .001, 9), (19, .01, 18), (19, 1.1, 18)]:
            scores = np.arange(1, n+1)
            np.testing.assert_array_equal(radii(scores, np.full(n, scale), [scale]), [expected])

    def test_distinct_unequal_weights_one_ulp_around_threshold(self):
        # 2 + 3 + 4 = 9. At 90%, test mass 1 is exactly the final finite boundary.
        weights = [2, 3, 4]
        targets = [np.nextafter(1., 0.), 1., np.nextafter(1., 2.)]
        np.testing.assert_array_equal(radii([1, 2, 3], weights, targets), [3, 3, np.inf])
        # Exact internal boundary at 8 / (2+6+1+1) = 0.8.
        np.testing.assert_array_equal(radii([1, 2, 3], [2, 6, 1], targets, .8), [2, 2, 3])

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

    def test_known_scale_rank_and_shift_invariance(self):
        # Recover the rank from independent access to the calibration innovations.
        seeds = np.random.SeedSequence([115621, 32]).spawn(4)
        cal_z = np.random.default_rng(seeds[1]).normal(size=256)
        expected = sorted(np.abs(cal_z))[231]
        first_hits = None
        for delta in (0., .5, 1., 1.5):
            row, trials = simulate(115621, 32, 256, 512, delta, include_reference=True)
            scales = np.exp(.65 * trials["x"])
            np.testing.assert_allclose(trials["normalized_radius"] / scales, expected)
            hits = trials["residual"] <= trials["normalized_radius"]
            if first_hits is not None:
                np.testing.assert_array_equal(hits, first_hits)
            first_hits = hits
            self.assertEqual(sum(row[f"q{q}_normalized_hit"] for q in range(1,5)), hits.sum())
            self.assertEqual(row["normalized_finite"], 512)

    def test_exploratory_no_quartile_and_infinite_reference(self):
        row, _ = simulate(3, 2, 1, 1, .5, include_reference=True)
        self.assertIsNone(row["normalized_median_finite_width"])
        self.assertEqual(row["normalized_finite"], 0)
        self.assertEqual(row["normalized_covered"], 1)
        empty = dict(q4_normalized_hit=0, q4_weighted_hit=0, q4_n=0)
        self.assertIsNone(subgroup_gain([empty, empty], 8, 4))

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
