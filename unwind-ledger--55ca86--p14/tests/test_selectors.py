import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SelectorReport(unittest.TestCase):
    def check_case(self, args, expected_exit, observations):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "ledger.py"), "run",
                                 str(ROOT / "examples/track.asm"), *args], text=True, capture_output=True)
        report = json.loads(result.stdout)
        self.assertEqual(result.returncode, expected_exit)
        self.assertEqual([(s["attempt"], s["outcome"], s["observed_attempts"]) for s in report["selectors"]],
                         observations)
        for s in report["selectors"]:
            if s["outcome"] == "hit":
                self.assertTrue(any(t["pc"] == s["pc"] and t.get("raised") == s["exception"] == "IO"
                                    for t in report["trace"]))
            else:
                self.assertNotIn("exception", s)

    def test_requested_hit(self):
        self.check_case(["--fail-at", "read#2"], 0, [(2, "hit", 2)])

    def test_requested_not_reached(self):
        self.check_case(["--fail-at", "read#3"], 0, [(3, "not-reached", 2)])

    def test_one_hit_one_missing(self):
        self.check_case(["--fail-at", "read#2", "--fail-at", "read#3"], 0,
                        [(2, "hit", 2), (3, "not-reached", 2)])

    def test_unobserved_budget(self):
        self.check_case(["--fail-at", "read#2", "--steps", "5"], 3, [(2, "budget-unobserved", 1)])
