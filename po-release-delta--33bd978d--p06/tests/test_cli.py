import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run([sys.executable, str(ROOT / 'po_delta.py'), *map(str, args)],
                          capture_output=True, text=True)


class ReleaseCheck(unittest.TestCase):
    def test_equal_translation_counts_hide_new_losses(self):
        proc = run(ROOT/'examples/baseline.po', ROOT/'examples/candidate.po', '--json')
        self.assertEqual(proc.returncode, 1, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report['baseline']['translated'], report['candidate']['translated'])
        self.assertEqual(report['counts']['introduced'], 2)
        self.assertEqual(report['counts']['fixed'], 1)
        self.assertEqual(report['counts']['inherited'], 1)
        self.assertEqual(report['counts']['removed'], 1)
        self.assertEqual(report['counts']['added'], 1)

    def test_self_comparison_does_not_block_on_existing_debt(self):
        path = ROOT/'examples/candidate.po'
        proc = run(path, path, '--json')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)['counts']['inherited'], 3)
