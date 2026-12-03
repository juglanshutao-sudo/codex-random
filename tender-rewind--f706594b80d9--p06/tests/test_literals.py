"""P06-1. Reproduce the reviewer's package through both public commands."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'examples/releases/01-tender.json'
OCID = 'ocds-213czf-000-00002'


def cli(command, *files):
    args = [sys.executable, 'rewind.py', command, *files, '--ocid', OCID]
    if command == 'history':
        args.extend(['--path', '/tender/submissionMethod', '--format', 'jsonl'])
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True)


class LiteralTests(unittest.TestCase):
    def test_review_package_and_field_deletion(self):
        pkg = json.loads(SOURCE.read_text())
        release = pkg['releases'][0]
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp)/'bad-list.json'
            release['tender']['submissionMethod'] = ['electronicSubmission', None]
            bad.write_text(json.dumps(pkg))
            for command in ('snapshot', 'history'):
                out = cli(command, bad)
                self.assertEqual((out.returncode, out.stdout), (2, ''))
                self.assertIn('/tender/submissionMethod/1 expects string, received null', out.stderr)
            release['tender']['submissionMethod'] = ['electronicSubmission']
            bad.write_text(json.dumps(pkg))
            release.update(id='remove-method', date='2016-01-02T09:30:00Z', tender={'submissionMethod': None})
            later = Path(tmp)/'deletion.json'
            later.write_text(json.dumps(pkg))
            snapshot = cli('snapshot', bad, later)
            self.assertEqual(snapshot.returncode, 0, snapshot.stderr)
            self.assertNotIn('submissionMethod', json.loads(snapshot.stdout)['tender'])
            last = json.loads(cli('history', bad, later).stdout.splitlines()[-1])
            self.assertEqual((last['operation'], last['before'], last['after']), ('remove',['electronicSubmission'],None))

    def test_nested_nullability_inside_whole_list(self):
        pkg = json.loads(SOURCE.read_text())
        tender = pkg['releases'][0]['tender']
        tender['amendments'] = [{'id': 'a', 'changes': [{'property': 'value.amount','former_value': None}]}]
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)/'nested.json'
            data.write_text(json.dumps(pkg))
            out = cli('snapshot', data)
            self.assertEqual(out.returncode, 0, out.stderr)
            changes = json.loads(out.stdout)['tender']['amendments'][0]['changes']
            self.assertIsNone(changes[0]['former_value'])
            tender['amendments'][0]['changes'][0]['property'] = None
            data.write_text(json.dumps(pkg))
            out = cli('snapshot', data)
            self.assertEqual(out.returncode, 2, out.stderr)
            self.assertIn('/changes/0/property expects string, received null', out.stderr)
