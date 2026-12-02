import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "examples" / "crossing.json"


class UserWorkflow(unittest.TestCase):
    def run_cli(self, filename):
        return subprocess.run([sys.executable, str(ROOT / "seatforge.py"), str(filename)],
                              capture_output=True, text=True)

    def test_truthful_assignment_and_strategic_score(self):
        result = self.run_cli(FIXTURE)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        ia, da = report["boston"], report["deferred"]
        self.assertEqual(ia["assignment"], {"Ada": "North", "Bao": None, "Cleo": "South"})
        self.assertEqual(da["assignment"], {"Ada": "North", "Bao": "South", "Cleo": None})
        self.assertEqual(ia["blocking_pairs"], [["Bao", "South"]])
        self.assertEqual(da["blocking_pairs"], [])
        self.assertEqual(ia["adjacent"]["eligible_students"], 2)
        self.assertEqual(da["adjacent"]["profitable_students"], 0)
        self.assertEqual(ia["adjacent"]["gains"][0],
                         {"student": "Bao", "swap_positions": [1, 2], "received": "South",
                          "true_rank_before": 3, "true_rank_after": 2})

    def test_malformed_market_is_rejected(self):
        for raw in ['{"students":{},"students":{},"priorities":{},"capacities":{}}',
                    '{"students":{"I":[]},"priorities":{"J":[]},"capacities":{"J":1}}',
                    '{"students":{},"priorities":{"J":[]},"capacities":{"J":true}}']:
            with self.subTest(raw=raw), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "market.json"
                path.write_text(raw)
                result = self.run_cli(path)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)

    def test_empty_lists_zero_capacity_and_multiseat(self):
        raw = {"students": {"I": ["X","Y"], "J": [], "K": ["Y"]},
               "priorities": {"X":["I","J","K"], "Y":["J","K","I"]},
               "capacities": {"X":0,"Y":2}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "market.json"
            path.write_text(json.dumps(raw))
            result = self.run_cli(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            for mechanism in json.loads(result.stdout).values():
                self.assertEqual(mechanism["assignment"], {"I":"Y","J":None,"K":"Y"})
                self.assertEqual(mechanism["blocking_pairs"], [])
