import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InputTests(unittest.TestCase):
    def test_bad_cases_fail_without_output(self):
        base = json.loads((ROOT/'examples/teaching-rig.json').read_text())
        for patch in ({'length_m':2.0}, {'segments':0}, {'segments':3.5},
                      {'length_uncertainty_m':-1}, {'weight_N_per_m':True},
                      {'height':2}, {'y_right_m':None}):
            with self.subTest(patch=patch), tempfile.TemporaryDirectory() as tmp:
                dest = Path(tmp)/'unused'
                result = subprocess.run([sys.executable,'-B','slack_span.py','-','--out',str(dest)],
                                        cwd=ROOT, input=json.dumps(base|patch),
                                        capture_output=True,text=True)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(dest.exists())

    def test_decimal_slack_beyond_binary_roundoff(self):
        data = (ROOT/'examples/near-taut.json').read_text().replace('5.000000001,',
                                                                  '5.00000000000000000001,')
        result = subprocess.run([sys.executable,'-B','slack_span.py','-'],
                                cwd=ROOT,input=data,capture_output=True,text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('无有限上界', result.stdout)
