import unittest
from pathlib import Path

from notebook import replay

SAMPLES = Path(__file__).resolve().parents[1] / 'examples'


class Witness(unittest.TestCase):
    def test_four_qubit_both_histories(self):
        for branch in ('0', '1'):
            report = replay((SAMPLES / 'four-qubit.circuit').read_text(), branch)
            before = report['initial']
            for step in report['steps']:
                if step['op'] == 'M':
                    q, = step['qubits']
                    proof = step['witness']
                    if q == 2:
                        self.assertEqual(proof['kind'], 'anticommutation')
                        self.assertEqual(before[proof['row']-1], proof['generator'])
                        self.assertIn(proof['generator'][1+q], 'XY')
                    else:
                        self.assertEqual(proof['kind'], 'signed_product')
                        if q == 0:
                            self.assertGreaterEqual(len(proof['rows']), 2)
                        sign = '-' if branch == '1' else '+'
                        self.assertEqual(proof['product'], sign + 'I'*q + 'Z' + 'I'*(3-q))
                before = step['generators']

    def test_y_witness_before_fork(self):
        report = replay((SAMPLES / 'phase.circuit').read_text())
        self.assertEqual(report['steps'][-1]['witness'], {
            'kind': 'anticommutation', 'row': 1, 'generator': '-Y', 'observable': '+Z'})
