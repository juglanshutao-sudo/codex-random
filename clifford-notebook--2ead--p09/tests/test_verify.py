from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest

from notebook import replay
from tests.test_oracle import circuits
from verify_trace import Invalid, verify

ROOT = Path(__file__).resolve().parents[1]


class IndependentReplay(unittest.TestCase):
    def test_all_reachable_prefixes(self):
        count = 0
        for source in circuits():
            paths = ['']
            mass = Fraction(0)
            while paths:
                report = replay(source, paths.pop())
                self.assertIn('verified', verify(source, report))
                count += 1
                if report['status'] == 'complete':
                    mass += Fraction(report['joint'])
                else:
                    paths.extend(child['choice'] for child in report['steps'][-1]['branches'])
            self.assertEqual(mass, 1)
        print(f'independent letter replay verified {count} traces', flush=True)

    def test_tampering(self):
        source = (ROOT / 'examples/four-qubit.circuit').read_text()
        one = replay(source, '1')
        fork = replay(source)
        mutations = [
            (one, ['steps', 1, 'generators', 0], '-XXII'),
            (one, ['steps', 4, 'witness', 'row'], 2),
            (one, ['steps', 4, 'witness', 'generator'], '-XXXX'),
            (one, ['steps', 5, 'witness', 'rows'], [1, 2]),
            (one, ['steps', 5, 'witness', 'product'], '+ZIII'),
            (one, ['steps', 6, 'outcome'], True),
            (one, ['steps', 4, 'conditional', '0'], '1/3'),
            (one, ['steps', 4, 'joint'], '1'),
            (one, ['steps', 4, 'line'], 9),
            (one, ['path'], '0'),
            (one, ['generators', 0], '+IIZI'),
            (one, ['source_sha256'], '0'*64),
            (fork, ['steps', 4, 'branches', 1, 'generators', 0], '+IIZI'),
            (fork, ['steps', 4, 'branches', 0, 'choice'], '1'),
            (fork, ['status'], 'complete'),
            (fork, ['steps'], fork['steps'][:-1]),
        ]
        for original, keys, replacement in mutations:
            with self.subTest(field=keys):
                changed = deepcopy(original)
                obj = changed
                for key in keys[:-1]:
                    obj = obj[key]
                obj[keys[-1]] = replacement
                with self.assertRaises(Invalid):
                    verify(source, changed)
        print(f'rejected {len(mutations)} targeted trace alterations', flush=True)

    def test_cli_checks(self):
        sample = ROOT / 'examples/four-qubit.circuit'
        trace = ROOT / 'evidence/v3-four-one.json'
        args = [sys.executable, str(ROOT / 'verify_trace.py'), str(sample)]
        good = subprocess.run([*args, str(trace)], capture_output=True, text=True)
        self.assertEqual(good.returncode, 0, good.stderr)
        bad = json.loads(trace.read_text())
        bad['steps'][5]['witness']['product'] = '+ZIII'
        for text in (json.dumps(bad), '[]', '{"x": 1, "x": 2}', '{}', '{'):
            result = subprocess.run([*args, '-'], input=text, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)
            self.assertEqual(result.stdout, '')
