"""Proofs are exchanged as JSON text. Exercise the text boundary in a new process."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class CertificateIO(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.proof = Path(work.name, 'proof.json')

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / 'fork_normal.py'), *map(str, args)],
                              cwd=ROOT, capture_output=True, text=True)

    def test_duplicate_names_in_every_kind_of_object(self):
        # Include even unknown nested extension objects; escaped equivalent keys
        # must collide once decoded. Array siblings may use the same field name.
        base = (ROOT / 'evidence/optimizer-proof.json').read_text()
        cases = [
            ('"verdict":', '"verdict":"nonconfluent", "verdict":', 'verdict'),
            ('"depth":', '"depth":0, "depth":', 'depth'),
            ('"overlap":', '"overlap":null, "overlap":', 'overlap'),
            ('"inner":', '"inner":"wrong", "inner":', 'inner'),
            ('"mgu": {}', '"mgu": {"?a":"a","?a":"b"}', '?a'),
            ('"status":', '"status":"unknown", "status":', 'status'),
            ('"rule":', r'"r\u0075le":"bogus", "rule":', 'rule'),
            ('"format":', '"extension":[{"v":1,"v":1}], "format":', 'v'),
        ]
        for before, after, key in cases:
            with self.subTest(key=key):
                self.proof.write_text(base.replace(before, after, 1))
                result = self.cli('verify', 'examples/optimizer.trs', self.proof)
                self.assertEqual(result.returncode, 2)
                self.assertIn(f'duplicate JSON key: {key!r}', result.stderr)
        self.assertEqual(self.cli('analyze', 'examples/optimizer.trs', '--depth', 0,
                                  '--proof', self.proof).returncode, 0)
        self.proof.write_text(self.proof.read_text().replace('"visited":', '"visited":2,"visited":', 1))
        self.assertIn("duplicate JSON key: 'visited'",
                      self.cli('verify', 'examples/optimizer.trs', self.proof).stderr)

    def test_valid_and_invalid_interchange(self):
        for name, args, expected in [('optimizer', [], 'locally-confluent'), ('counterexample', [], 'nonconfluent'),
                                     ('optimizer', ['--depth','0'], 'unknown')]:
            rules = 'examples/' + name + '.trs'
            self.assertEqual(self.cli('analyze', rules, '--proof', self.proof, *args).returncode, 0)
            result = self.cli('verify', rules, self.proof)
            self.assertEqual(result.returncode, 0)
            self.assertIn(expected, result.stdout)
        base = self.proof.read_text()
        for token in ('NaN','Infinity','-Infinity'):
            self.proof.write_text(base.replace('"format":', f'"extra":{token},"format":', 1))
            r = self.cli('verify', rules, self.proof)
            self.assertEqual(r.returncode, 2)
            self.assertIn('invalid JSON number', r.stderr)
        self.proof.write_text(base[:-3])
        self.assertEqual(self.cli('verify', rules, self.proof).returncode, 2)
        self.proof.write_text(base)
        self.assertEqual(self.cli('verify', 'examples/cycle.trs', self.proof).returncode, 2)
