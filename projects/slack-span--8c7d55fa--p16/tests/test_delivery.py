import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DeliveryTests(unittest.TestCase):
    def test_demo_outputs_and_safe_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'sheet'
            cmd = [sys.executable, '-B', 'slack_span.py', 'examples/teaching-rig.json', '--out', str(out)]
            done = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            result = json.loads((out / 'summary.json').read_text())
            self.assertTrue(result['audit']['passed'])
            with (out / 'marks.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 13)
            self.assertGreater(float(rows[-1]['s_m']), 2)
            self.assertTrue((out / 'profile.png').read_bytes().startswith(b'\x89PNG'))
            with (out / 'supports.csv').open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 2)
            retry = subprocess.run(cmd, cwd=ROOT, capture_output=True)
            self.assertNotEqual(retry.returncode, 0)
            self.assertTrue((out / 'profile.png').is_file())
