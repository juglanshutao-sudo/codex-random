import csv
import json
import random
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import probe
import relay


class RelayTests(unittest.TestCase):
    def test_near_tie(self):
        self.assertEqual(relay.plan_batch(2, 2, 0.49999999999999994, 1), [2])

    def test_exhaustive_independent_optimum_and_costs(self):
        for p, rho in [(Fraction(1, 10), Fraction(3, 4)), (Fraction(1, 3), 0)]:
            distribution = list(probe.enumeration(7, p, rho))
            oracle = {}
            for plan in probe.partitions(7, 4):
                cost = sum(w * probe.cost_on_bits(plan, bits) for bits, w in distribution)
                self.assertAlmostEqual(float(cost), relay.expected(plan, float(p), float(rho)), places=12)
                oracle[plan] = cost
            winner = tuple(relay.plan_batch(7, 4, float(p), float(rho)))
            self.assertEqual(oracle[winner], min(oracle.values()))

    def test_flags_and_accounting_for_all_small_inputs(self):
        for bits, _ in probe.enumeration(6, Fraction(1, 2), Fraction(1, 2)):
            encoded = ''.join(map(str, bits))
            for plan in probe.partitions(6, 3):
                result = relay.inspect_batch(plan, encoded, trace=True)
                self.assertEqual(result['defect_indices'], [i for i, v in enumerate(bits) if v])
                self.assertEqual(result['calls'], probe.cost_on_bits(plan, bits))
                self.assertEqual(result['individual_tests'], sum(g['individually_tested'] for g in result['trace']))

    def test_boundaries(self):
        self.assertEqual(relay.plan_batch(19, 32, 0, .7), [19])
        self.assertEqual(relay.plan_batch(7, 4, 1, .8), [1] * 7)
        self.assertEqual(relay.plan_batch(3, 1, .3, 1), [1, 1, 1])
        self.assertEqual(relay.inspect_batch([1], '1')['calls'], 1)
        bits = relay.sample_batch(193, .5, 1, random.Random(1))
        self.assertEqual(len(set(bits)), 1)
        self.assertEqual(relay.group_cost(13, .25, 1), 4.25)

    def test_cli_file_round_trip(self):
        p = subprocess.run([sys.executable, '-B', 'relay.py', 'inspect', '--file', 'examples/relays.bits',
                            '--rho', '.75', '--rate', '.1', '--cap', '8'],
                           capture_output=True, check=True, text=True)
        self.assertEqual(json.loads(p.stdout), json.loads(Path('examples/inspection.json').read_text()))

    def test_invalid_requests(self):
        for args in [('plan', '--count', '0', '--rate', '.1', '--rho', '.5'),
                     ('plan', '--count', '1', '--rate', 'nan', '--rho', '.5'),
                     ('inspect', '--bits', '1Y', '--rate', '.1', '--rho', '.5'),
                     ('inspect', '--file', 'missing.bits', '--rate', '.1', '--rho', '.5'),
                     ('experiment', '--out', '.', '--trials', '1')]:
            p = subprocess.run([sys.executable, '-B', 'relay.py', *args], capture_output=True)
            self.assertEqual(p.returncode, 2)
            self.assertFalse(p.stdout)
        with self.assertRaises(ValueError):
            relay.inspect_batch([2], '000')

    def test_evidence_is_reproducible(self):
        with tempfile.TemporaryDirectory() as destination:
            out = Path(destination)
            summary = relay.experiment(out, 256, 1951)
            self.assertTrue(summary['hypothesis_supported'])
            for name in ['summary.json', 'conditions.csv', 'mismatch.csv', 'paired_trials.csv']:
                self.assertEqual((out/name).read_bytes(), (Path('evidence')/name).read_bytes())
            with (out/'mismatch.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            counter = next(r for r in rows if r['rate'] == '0.05'
                           and r['true_rho'] == '0.0' and r['assumed_rho'] == '0.9')
            self.assertGreater(float(counter['excess_vs_oracle']), 25)


if __name__ == '__main__':
    unittest.main()
