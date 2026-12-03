import json
from pathlib import Path
import subprocess
import sys
import unittest

from notebook import parse, replay

ROOT = Path(__file__).resolve().parents[1]


def run(*args, source=None):
    return subprocess.run([sys.executable, str(ROOT / 'notebook.py'), *args],
                          input=source, capture_output=True, text=True)


class UserJourney(unittest.TestCase):
    def test_bell_replay(self):
        sample = str(ROOT / 'examples/bell.circuit')
        initial = json.loads(run(sample, '--json').stdout)
        self.assertEqual(initial['status'], 'choice_required')
        for option in initial['steps'][-1]['branches']:
            traced = json.loads(run(sample, '--choose', option['choice'], '--json').stdout)
            self.assertEqual(traced['status'], 'complete')
            self.assertEqual([s['outcome'] for s in traced['steps'] if s['op'] == 'M'],
                             [option['outcome']] * 3)
            self.assertEqual(traced['joint'], '1/2')

    def test_input_errors(self):
        for source in ['QUBITS 0', 'QUBITS 65', 'QUBITS 2\nCNOT 0 0', 'QUBITS 2\nH -1',
                       'QUBITS 2\nM 2', 'QUBITS 1\nT 0', '# empty',
                       'QUBITS 1\n' + 'H 0\n' * 4097]:
            with self.subTest(source=source[:40]), self.assertRaises(ValueError):
                parse(source)
        for choices in ('0', 'x'):
            result = run('-', '--choose', choices, source='QUBITS 1\nM 0')
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)
            self.assertEqual(result.stdout, '')
        self.assertEqual(run('-', source='#' * 262145).returncode, 2)

    def test_no_tree_expansion(self):
        source = 'QUBITS 1\n' + 'H 0\nM 0\n' * 80
        report = replay(source, '1' * 80)
        self.assertEqual(report['joint'], f'1/{2**80}')
        self.assertEqual(len(report['steps']), 160)

    def test_header_only_and_little_endian(self):
        self.assertEqual(replay('QUBITS 2')['initial'], ['+ZI', '+IZ'])
        self.assertEqual(replay('QUBITS 2\nH 0')['generators'], ['+XI', '+IZ'])
