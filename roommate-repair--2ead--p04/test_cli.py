"""Command-line contract tests with real files and subprocess exit codes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, '-B', str(ROOT/'repair.py'), *args],
                          input=stdin, capture_output=True, text=True)


class CommandTests(unittest.TestCase):
    def test_cycle_roundtrip_and_tamper(self):
        profile = str(ROOT/'examples/cycle4.json')
        result = cli('solve', profile)
        self.assertEqual(result.returncode, 0, result.stderr)
        cert = json.loads(result.stdout)
        self.assertEqual(cert['cost'], 1)
        with tempfile.TemporaryDirectory() as directory:
            saved = Path(directory)/'repair.json'
            saved.write_text(result.stdout)
            checked = cli('verify', profile, str(saved), '--optimal')
            self.assertEqual(checked.returncode, 0, checked.stderr)
            cert['swaps'][0]['left'] = cert['swaps'][0]['right']
            saved.write_text(json.dumps(cert))
            wrong = cli('verify', profile, str(saved))
            self.assertEqual(wrong.returncode, 2)
            self.assertIn('adjacent', wrong.stderr)

    def test_scope_is_requested_by_checker(self):
        case = str(ROOT/'examples/shared6.json')
        target = str(ROOT/'examples/target6.json')
        result = cli('solve', case, '--matching', target)
        self.assertEqual(result.returncode, 0, result.stderr)
        cert = json.loads(result.stdout)
        self.assertEqual(cert['cost'], 2)
        self.assertEqual(cert['blockers_before'], [['A', 'B'], ['A', 'C']])
        good = cli('verify', case, '-', '--matching', target, '--optimal', stdin=result.stdout)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(cli('verify', case, '-', stdin=result.stdout).returncode, 2)

    def test_two_names_and_malformed_data(self):
        tiny = json.dumps({'甲':['乙'], '乙':['甲']}, ensure_ascii=False)
        self.assertEqual(json.loads(cli('solve', '-', stdin=tiny).stdout)['cost'], 0)
        for invalid in ('{}', 'null', 'not JSON', '{"a":["b"],"a":["b"],"b":["a"]}',
                        '{"a":["a"],"b":["a"]}', '{"a":["b"],"b":[{}]}',
                        '{"a":["b"],"b":["a"],"c":[]}'):
            with self.subTest(invalid=invalid):
                result = cli('solve', '-', stdin=invalid)
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr.startswith('error:'))
                self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
