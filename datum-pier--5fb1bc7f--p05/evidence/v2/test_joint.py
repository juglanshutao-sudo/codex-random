import json
from pathlib import Path
import sys
from decimal import Decimal
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pier


class JointTests(unittest.TestCase):
    def load(self, name):
        return pier.read_case(ROOT / 'examples' / (name + '.json'))

    def test_conflict_and_direction(self):
        p = self.load("pair-conflict")
        result = pier.audit(p)
        self.assertEqual(result['status'], 'rejected')
        pair, = result['pair_intersections']
        self.assertEqual((pair['a'], pair['b']), ('MLLW', 'MHW'))
        self.assertEqual((pair['lower_m'], pair['upper_m'], pair['gap_m']), ('1.595','1.593','0.002'))
        self.assertEqual((pair['lower_sources'], pair['upper_sources']), (['界限乙'],['界限甲']))
        self.assertTrue(all('output_m' not in r for r in result['observations']))
        rows = pier.unpack(p,'marks').decode()
        p['marks'] = pier.content(rows.replace('MHW,2.000,MLLW,3.596', 'MLLW,3.596,MHW,2.000').encode())
        self.assertEqual(pier.audit(p)['pair_intersections'], [pair])

    def test_touching_and_real_intervals(self):
        p = self.load("pair-conflict")
        p['marks'] = pier.content(pier.unpack(p,'marks').replace(b'3.596',b'3.594'))
        result = pier.audit(p)
        pair, = result['pair_intersections']
        self.assertEqual(result['status'], 'pass')
        self.assertEqual(pair['lower_m'], pair['upper_m'])
        for name in ("sheet","mdapi"):
            result = pier.audit(self.load(name))
            self.assertEqual(result['status'], 'pass')
            self.assertEqual(result['pair_intersections'][0]['status'], 'feasible')

    def test_v1_report_preserves_inputs_and_checks_current_rules(self):
        report = pier.reopen(ROOT / 'evidence' / 'observed-report.json')
        self.assertEqual(report['result']['status'], 'pass')
        self.assertIn('pair_intersections',report['result'])
