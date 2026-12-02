import itertools
import json
import math
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sine_stack import plan


def load(name):
    return json.loads((ROOT / 'examples' / f'{name}.json').read_text())


class Selection(unittest.TestCase):
    def test_eighty_degrees_changes_winner(self):
        r = plan(load('high-angle'))
        self.assertEqual(r['height_choice']['pieces'], ['G99.8'])
        self.assertEqual(r['angle_choice']['pieces'], ['G97'])
        bracket = r['by_count'][1]['bracket']
        self.assertEqual([b['side'] for b in bracket], ['below', 'above'])
        self.assertAlmostEqual(bracket[0]['signed_angle_error_arcsec']/3600, -4.06987, places=5)
        self.assertAlmostEqual(bracket[1]['signed_angle_error_arcsec']/3600, 6.37569, places=5)

    def test_exact_match_still_reports_both_neighbors(self):
        cfg = load('midpoint')
        cfg['inventory'].append(dict(id='middle', mm=5, qty=1, bound_nm=1))
        self.assertEqual([b['side'] for b in plan(cfg)['by_count'][1]['bracket']],
                         ['below', 'matched', 'above'])

    def test_tighter_stack_found_despite_sample_cap(self):
        result = plan(load('bench'), samples=1, tolerance_arcsec='1.55')
        self.assertEqual(result['by_count'][2]['stacks'][0]['pieces'], ['D','D'])
        self.assertTrue(result['by_count'][2]['more_stacks'])
        self.assertEqual(result['tolerance']['stack']['pieces'], ['D','D'])
        self.assertEqual(result['tolerance']['status'], 'met')
        self.assertEqual(plan(load('bench'), tolerance_arcsec='1')['tolerance']['status'],
                         'unattainable')

    def test_robust_can_choose_non_neighbor(self):
        cfg = load('midpoint')
        cfg['inventory'] = [dict(id='inaccurate',mm='5',qty=1,bound_nm=10000),
                            dict(id='neighbor',mm='4.9999',qty=1,bound_nm=4000),
                            dict(id='farther',mm='4.9998',qty=1,bound_nm=5)]
        self.assertEqual(plan(cfg, tolerance_arcsec=8)['tolerance']['stack']['pieces'],
                         ['farther'])

    def test_zero_and_clipped(self):
        cfg = load('midpoint')
        cfg.update(center_bound_nm=0)
        cfg['inventory'] = [dict(id='exact', mm='5', qty=1, bound_nm=0)]
        self.assertEqual(plan(cfg,tolerance_arcsec=0)['tolerance']['status'],'met')
        cfg.update(angle_deg=90)
        cfg['inventory'] = [dict(id='edge',mm='10',qty=1,bound_nm=1)]
        self.assertEqual(plan(cfg,tolerance_arcsec=2)['tolerance']['status'],'unattainable')

    def test_zero_tolerance_does_not_snap_target_to_a_femtometre(self):
        cfg = load('midpoint')
        cfg.update(center_bound_nm=0, angle_deg='30.00000000000000001')
        cfg['inventory'] = [dict(id='exact-half', mm='5', qty=1, bound_nm=0)]
        r = plan(cfg,tolerance_arcsec=0)
        self.assertEqual(r['status'], 'target_matched')  # Rounded nominal height only.
        self.assertEqual(r['tolerance']['status'], 'unattainable')

    def test_resource_limit_is_reported_as_incomplete(self):
        with patch('sine_stack.MAX_BAND_HEIGHTS', 0), self.assertRaisesRegex(ValueError,'允差带搜索'):
            plan(load('bench'), tolerance_arcsec='1.55')
        with patch('sine_stack.MAX_COST_STATES', 0), self.assertRaisesRegex(ValueError,'公差择优搜索'):
            plan(load('bench'))

    def test_sparse_inventory(self):
        cfg = load('bench')
        cfg['inventory'][0]['mm'] = '49.999999'
        cfg['center_bound_nm'] = 0
        r = plan(cfg, tolerance_arcsec='0.5')
        self.assertEqual(r['search'], 'sparse')
        self.assertEqual(r['tolerance']['stack']['pieces'], ['A'])

    def test_exhaustive_tolerance(self):
        rng = random.Random(91)
        for _ in range(50):
            cfg = load('midpoint')
            cfg.update(angle_deg=rng.randint(12,76),joint_bound_nm=120, max_blocks=3)
            cfg['inventory'] = [dict(id=str(i),mm=rng.randint(1,6),
                                    qty=1,bound_nm=rng.randint(1,600_000))
                                for i in range(7)]
            tol = rng.randint(3,11)*3600
            expected = []
            for k in range(4):
                for parts in itertools.combinations(cfg['inventory'], k):
                    h = sum(p['mm'] for p in parts)*10**6
                    b = sum(p['bound_nm'] for p in parts)+max(0,k-1)*120
                    low, high = (h-b)/10_000_100, (h+b)/9_999_900
                    if not 0 <= low <= high <= 1:
                        continue
                    worst = max(abs(math.degrees(math.asin(s))-cfg['angle_deg'])*3600
                                for s in (low,high))
                    if worst <= tol:
                        expected.append((k,worst))
            got = plan(cfg, tolerance_arcsec=tol)['tolerance']
            if expected:
                k,worst = min(expected)
                self.assertEqual(len(got['stack']['pieces']), k)
                self.assertAlmostEqual(got['stack']['worst_angle_error_arcsec'],worst,places=6)
            else:
                self.assertEqual(got['status'],'unattainable')
