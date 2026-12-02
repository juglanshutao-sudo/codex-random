import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def call(data, file=False, extra=()):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'input.json'
        if file:
            path.write_bytes(data)
        return subprocess.run([sys.executable, '-B', str(ROOT/'verdict.py'),
                               str(path) if file else '-', *extra], input=data, capture_output=True,
                              env=dict(os.environ, PYTHONIOENCODING='ascii:strict'))


class TransportTest(unittest.TestCase):
    def test_invalid_utf8_and_surrogates_on_both_transports(self):
        for bad in (b'\xff', br'\ud800', br'\udc80'):
            for where in ('name', 'id'):
                raw = (b'{"intervals":["'+bad+b'"],"constraints":[]}' if where == 'name' else
                       b'{"intervals":["x"],"constraints":[{"id":"'+bad+
                       b'","left":"x","right":"x","allow":["equals"]}]}')
                for file in (False, True):
                    with self.subTest(bad=bad, where=where, file=file):
                        result = call(raw, file)
                        self.assertEqual(result.returncode, 2)
                        self.assertEqual(result.stdout, b'')
                        self.assertNotIn(b'Traceback', result.stderr)
                        self.assertIn(b'input:', result.stderr)

    def test_non_bmp_round_trip(self):
        for ascii_mode in (True,False):
            raw = json.dumps({'intervals':['🌒'],'constraints':[]}, ensure_ascii=ascii_mode).encode()
            for file in (True,False):
                result = call(raw, file)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('🌒', json.loads(result.stdout.decode('utf-8'))['witness'])

    def test_explicit_empty_report_path(self):
        result = call(b'{"intervals":[],"constraints":[]}', extra=['--check-witness',''])
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b'')
        self.assertIn(b'report path', result.stderr)
