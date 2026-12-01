import csv
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GAME = {"name":"District council","quota":6,"members":[
    {"name":"Harbor","weight":4},{"name":"Hill","weight":4},{"name":"Vale","weight":1}]}


def run(args, data):
    return subprocess.run([sys.executable, '-B', str(ROOT/'swing.py'), *args, '-'],
                          text=True, input=json.dumps(data), capture_output=True)


class StudentWorkflow(unittest.TestCase):
    def test_json_named_witness_and_dummy(self):
        result = run(['report', '--json'], GAME)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        first, _, small = report['members']
        self.assertEqual(first['witness']['losing'], ['Hill'])
        self.assertEqual([small['seat_share'], small['banzhaf'], small['shapley_shubik']], ['1/9','0','0'])

    def test_sweep_keeps_ids_and_reaches_endpoints(self):
        result = run(['sweep', '--first','5','--last','9'], GAME)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = list(csv.DictReader(io.StringIO(result.stdout)))
        self.assertEqual(len(rows), 15)
        self.assertEqual([r['banzhaf'] for r in rows if r['member']=='Vale'], ['1/3','0','0','0','1/3'])

    def test_unusable_inputs_explain_the_error(self):
        for patch in ({"quota":0}, {"quota":10}, {"members":[{"name":"A","weight":True}]},
                      {"members":[{"name":"A","weight":2},{"name":"A","weight":4}]}):
            result = run(['report'], GAME | patch)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)
            self.assertFalse(result.stdout)
