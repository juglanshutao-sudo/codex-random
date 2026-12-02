"""Exhaustive, full-integer schedule comparison for the follow-up experiment."""
import csv
from fractions import Fraction as F
import itertools
from pathlib import Path
import subprocess
import sys
import unittest

from oracle import comparison, optimal_schedule
from restart import load_pmf
from v0_probe import branch


ROOT = Path(__file__).resolve().parent


def all_schedules(d, cost):
    if d == 0:
        yield []
        return
    yield [d]
    for k in range(1, d - cost):
        for tail in all_schedules(d - k - cost, cost):
            yield [k] + tail


class OracleTests(unittest.TestCase):
    def test_all_integer_schedules_against_branch_tree(self):
        for name in ('mixed', 'mixed_cost', 'bimodal', 'constant'):
            path = ROOT / 'examples' / (name + '.csv')
            dist = load_pmf(path)
            with path.open() as stream:
                pairs = [(int(r['time']), F(r['probability'])) for r in csv.DictReader(stream)]
            for d, c in itertools.product(range(9), range(4)):
                with self.subTest(name=name, d=d, c=c):
                    optimum, caps = optimal_schedule(dist, d, c)
                    reference = max(branch(pairs, p, d, c) for p in all_schedules(d, c))
                    self.assertEqual(optimum, reference)
                    self.assertEqual(branch(pairs, caps, d, c), reference)

    def test_strict_gaps(self):
        cases = [('mixed', 5, 0, F(13, 16), F(55, 64)),
                 ('mixed_cost', 6, 1, F(3, 4), F(7, 9))]
        for name, d, c, fixed, variable in cases:
            result = comparison(load_pmf(ROOT / 'examples' / (name + '.csv')), d, c)
            self.assertEqual(result[:2], (fixed, variable))

    def test_followup_grid_and_scenarios_replay(self):
        cmds = [(['study'], 'variable-cutoffs.csv'),
                (['case', 'examples/mixed.csv', '--deadline', '5', '--cost', '0'], 'mixed.txt'),
                (['case', 'examples/mixed_cost.csv', '--deadline', '6', '--cost', '1'], 'mixed-cost.txt')]
        for args, filename in cmds:
            actual = subprocess.check_output([sys.executable, '-B', 'oracle.py', *args], cwd=ROOT)
            self.assertEqual(actual, (ROOT / 'evidence' / filename).read_bytes())


if __name__ == '__main__':
    unittest.main()
