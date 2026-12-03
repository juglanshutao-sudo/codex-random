from pathlib import Path
import unittest

from compare import contrast
from kam import inspect, read_ang


class ComparisonTests(unittest.TestCase):
    def test_paired_fixture_matches_separate_runs(self):
        scan = read_ang(Path(__file__).parent/'examples/check.ang')
        pixels, summary = contrast(scan,0,1)
        for p in pixels:
            for threshold, suffix in [(0,'low'),(1,'high')]:
                solo = inspect(scan,p['col'],p['row'],threshold)
                self.assertEqual(solo['valid_neighbors'],p[f'support_{suffix}'])
                self.assertEqual(solo['kam_deg'],p[f'kam_{suffix}_deg'])
            if not p['support_low']:
                self.assertIsNone(p['paired_delta_deg'])
        self.assertEqual(pixels[0]['added_directions'],'down')
        self.assertAlmostEqual(pixels[0]['paired_delta_deg'],.5)
        self.assertEqual(pixels[2]['zone'],'phase_contact')
        self.assertEqual(pixels[-1]['zone'],'unindexed')
        self.assertEqual(sum(g['pixels'] for g in summary['phase_and_contact']),len(pixels))

    def test_empty_cohort_and_threshold_validation(self):
        scan = read_ang(Path(__file__).parent/'examples/check.ang')
        _, summary = contrast(scan,1,5)
        for group in summary['phase_and_contact']:
            if group['zone']=='unindexed':
                self.assertEqual(group['missing_both'],group['pixels'])
                self.assertIsNone(group['paired_median_delta_deg'])
        for low, high in [(5,1),(2,2),(0,181),(-1,2),(float('nan'),5)]:
            with self.assertRaises(ValueError):
                contrast(scan,low,high)
