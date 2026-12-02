import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT/'examples'/'expedition.json'
CERT = ROOT/'examples'/'expedition.cert.json'


def replay(*options, cert=CERT, data=None):
    return subprocess.run([sys.executable, str(ROOT/'divvy.py'), 'replay', str(CASE), str(cert), *options],
                          text=True,input=data,capture_output=True)


class Narration(unittest.TestCase):
    def test_replay_reports_hands_utilities_and_pair_arithmetic(self):
        run = replay()
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertIn('Step 13',run.stdout)
        self.assertIn('"Bao" receives ["Lead line", "Chronometer"] from "Dee"',run.stdout)
        self.assertIn('Own value 15 -> 16',run.stdout)
        self.assertIn('"Bao" viewing "Ada": 17 < 20',run.stdout)
        self.assertIn('remove "Chart" (9), leaving 11 <= 17',run.stdout)

    def test_indexed_step_omits_other_events_and_shows_candidates(self):
        run = replay('--step','2')
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertIn('Step 2',run.stdout)
        self.assertNotIn('Step 1',run.stdout)
        self.assertNotIn('Ordered EF1 comparisons',run.stdout)
        self.assertIn('Unenvied before the gift: "Bao", "Cy", "Dee", "Eli"',run.stdout)
        self.assertIn('Own value 0 -> 3',run.stdout)
        self.assertEqual(replay('--step','16').returncode,2)

    def test_bad_tail_prevents_even_first_step_output(self):
        cert=json.loads(CERT.read_text())
        cert['ef1'][-1]['after']='999'
        run=replay('--step','1',cert='-',data=json.dumps(cert))
        self.assertEqual(run.returncode,1,run.stderr)
        self.assertEqual(run.stdout,'')
