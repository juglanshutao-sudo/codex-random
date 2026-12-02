import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sine_stack import plan

def sample(name):
    return json.loads((ROOT / 'examples' / (name + '.json')).read_text())

class Bench(unittest.TestCase):
    def test_exact_and_tradeoff(self):
        report = plan(sample('bench'))
        self.assertEqual(report['status'], 'target_matched')
        self.assertEqual(report['recommended_count'], 2)
        result = report['by_count'][2]
        self.assertEqual(len(result['stacks']), 2)
        self.assertEqual({tuple(item['pieces']) for item in result['stacks']},
                         {('B', 'C'), ('D', 'D')})
        self.assertEqual(report['by_count'][1]['abs_height_error_fm'], 5_000_000_000)
        chosen = next(s for s in result['stacks'] if s['pieces'] == ['B','C'])
        self.assertEqual(chosen['height_bound_nm'], 185)
        self.assertAlmostEqual(chosen['angle_interval_deg'][0],
                               math.degrees(math.asin(49.999815 / 100.001)), places=11)
    def test_tie_and_truncation(self):
        r = plan(sample('midpoint'))
        self.assertEqual([s['height_nm'] for s in r['by_count'][1]['stacks']],
                         [4999000, 5001000])
        self.assertTrue(plan(sample('bench'), 1)['by_count'][2]['more_stacks'])
    def test_beyond_inventory_and_singular(self):
        cfg = sample('midpoint')
        cfg['angle_deg'] = 90
        self.assertEqual(plan(cfg)['status'], 'above_available_height')
        cfg['inventory'][1]['mm'] = '10'
        row = plan(cfg)['by_count'][1]['stacks'][0]
        self.assertEqual(row['angle_interval_deg'][1], 90)
        self.assertTrue(row['interval_domain_clipped'])
    def test_no_positive_stack(self):
        cfg = sample('bench')
        cfg['center_mm'] = 1
        self.assertEqual(plan(cfg)['status'], 'no_positive_stack')
        cfg['angle_deg'] = 0
        self.assertEqual(plan(cfg)['recommended_count'], 0)
    def test_quantity_exhaustive_oracle(self):
        rng = random.Random(168)
        for _ in range(80):
            sizes = [rng.randint(1, 18) for _ in range(5)]
            qty = [rng.randint(1, 2) for _ in sizes]
            limit = rng.randint(1, 5)
            cfg = {'center_mm': 32, 'angle_deg': 30, 'center_bound_nm': 0,
                   'joint_bound_nm': 0, 'max_blocks': limit,
                   'inventory': [dict(id=str(i), mm=s, qty=q, bound_nm=0)
                                 for i, (s, q) in enumerate(zip(sizes, qty))]}
            seen = {}
            for picks in itertools.product(*(range(q + 1) for q in qty)):
                k = sum(picks)
                height = sum(s*n for s, n in zip(sizes, picks))
                if k <= limit and height <= 32:
                    seen.setdefault(k, []).append((abs(height-16), height, picks))
            rows = plan(cfg, 200)['by_count']
            self.assertEqual([r['count'] for r in rows], sorted(seen))
            for row in rows:
                items = seen[row['count']]
                best = min(e for e, _, _ in items)
                answers = {(h, p) for e, h, p in items if e == best}
                actual = {(s['height_nm']//1_000_000,
                           tuple(s['pieces'].count(str(i)) for i in range(5)))
                          for s in row['stacks']}
                self.assertEqual(actual, answers)
                self.assertEqual(row['abs_height_error_fm'], best*10**12)
    def test_invalid(self):
        for key, val in [('angle_deg',91),('center_mm',0),('max_blocks',False),
                         ('angle_deg','NaN'),('center_bound_nm',100_000_000)]:
            cfg = sample('bench')
            cfg[key] = val
            with self.assertRaises(ValueError):
                plan(cfg)
    def test_cli(self):
        p = subprocess.run([sys.executable, '-B', ROOT/'sine_stack.py',
                            ROOT/'examples/bench.json', '--json'], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)['recommended_count'], 2)

if __name__ == '__main__':
    unittest.main()
