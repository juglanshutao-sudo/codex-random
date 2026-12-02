import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


def probe(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "seatforge.py"),
                           str(ROOT / "examples" / "missed-adjacent.json"), *args],
                          capture_output=True, text=True)


class Counterfactual(unittest.TestCase):
    def test_probe_nonadjacent_report(self):
        p = probe("--replay", "1", '["0","2","1"]')
        self.assertEqual(p.returncode, 0, p.stderr)
        out = json.loads(p.stdout)
        self.assertEqual(out["report"], ["0","2","1"])
        ia = out["boston"]
        self.assertEqual([ia["truthful_assignment"], ia["replayed_assignment"]], [None,"0"])
        self.assertEqual([ia["true_rank_before"], ia["true_rank_after"]], [4,3])
        self.assertTrue(ia["gain_missed_by_adjacent_audit"])
        self.assertFalse(out["deferred"]["gain_missed_by_adjacent_audit"])

    def test_probe_empty_and_invalid_reports(self):
        success = probe("--replay", "3", "[]")
        self.assertEqual(success.returncode, 0, success.stderr)
        self.assertIsNone(json.loads(success.stdout)["boston"]["replayed_assignment"])
        for i, report in [("3",'["2"]'),("missing","[]"),("0",'["1","1"]')]:
            p = probe("--replay",i,report)
            self.assertEqual((p.returncode,p.stdout),(2,""))
