import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CompleteFrontier(unittest.TestCase):
    def test_reviewer_case_has_school_zero_beyond_adjacent_moves(self):
        process = subprocess.run([sys.executable, "-B", str(ROOT/"seatforge.py"),
                                  str(ROOT/"examples"/"missed-adjacent.json"), "--frontier"],
                                 capture_output=True, text=True)
        self.assertEqual(process.returncode,0,process.stderr)
        result = json.loads(process.stdout)
        candidate = result["students"]["1"]
        self.assertEqual(candidate["best_acceptable"], "0")
        self.assertEqual(candidate["attainable_schools"], ["0"])
        self.assertEqual(candidate["first_choice_competition"]["0"], 0)
        self.assertTrue(candidate["outside_attainable"])
        self.assertTrue(candidate["gain_missed_by_adjacent_audit"])
        self.assertEqual(candidate["witness_report"], ["0","2","1"])
        # A student who listed no acceptable schools can still submit any report.
        self.assertIsNone(result["students"]["2"]["best_acceptable"])
        self.assertEqual(result["students"]["2"]["attainable_schools"], [])

    def test_unlisted_seat_open_and_outside_beats_unacceptable(self):
        from seatforge import frontier, parse_market
        data = {"students":{"A":[],"B":["S"]},
                "capacities":{"S":1,"T":0},
                "priorities":{"S":["A","B"],"T":["B","A"]}}
        result = frontier(parse_market(data))["students"]
        self.assertEqual(result["A"]["attainable_schools"], ["S"])
        self.assertIsNone(result["A"]["best_acceptable"])
        self.assertEqual(result["A"]["witness_report"], [])
        self.assertEqual(result["B"]["best_acceptable"], "S")
        self.assertEqual(result["B"]["first_choice_competition"]["S"], 0)
