from pathlib import Path
import json
import subprocess
import sys
import unittest

from compare_tail import compare_reports
from dominant_slot import Frame, simulate


HERE = Path(__file__).parent


class TailComparison(unittest.TestCase):
    def cli(self, path, value):
        return subprocess.run([sys.executable, "-B", str(HERE / "dominant_slot.py"), str(path),
                               "--format", "json", "--compare-tail", str(value)],
                              capture_output=True, text=True)

    def test_arrival_edge_and_wait_deltas(self):
        result = self.cli(HERE / "examples/arrival-edge.json", 3)
        self.assertEqual(result.returncode, 0)
        a = json.loads(result.stdout)
        self.assertEqual([r["start"] for r in a["base_rounds"]], [0,17,34])
        self.assertEqual([r["start"] for r in a["variant_rounds"]], [0,18,36])
        self.assertEqual(a["first_changed_decision"], 2)
        self.assertEqual([r["wait_delta"] for r in a["frames"]], [0,19,-16])
        self.assertEqual(a["variant_rounds"][1]["losses"],
                         [{"frame":"queued", "field":"ID10", "logical":1, "tick":19}])

    def test_verified_record_as_baseline_and_equal_tails(self):
        result = self.cli(HERE / "evidence/replay.json", 9)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Verified", result.stderr)
        a = json.loads(result.stdout)
        self.assertEqual(a["base_rounds"], a["variant_rounds"])
        self.assertIsNone(a["first_changed_decision"])
        self.assertTrue(all(f["wait_delta"] == 0 for f in a["frames"]))

    def test_pure_clock_shift_no_change_of_decision(self):
        frames = [Frame("a","A",0,7,"data"), Frame("b","B",0,1,"data")]
        a = compare_reports(simulate(0, frames), simulate(1, frames))
        self.assertIsNone(a["first_changed_decision"])
        self.assertEqual(a["frames"][0]["wait_delta"], 1)

    def test_variant_tie_pending_and_never_attempted(self):
        frames = [Frame("start","A",0,0,"data"), Frame("q","B",1,2,"remote"),
                  Frame("at18","C",18,2,"remote"), Frame("future","D",180,1,"data")]
        a = compare_reports(simulate(2, frames), simulate(3, frames))
        self.assertEqual((a["base_status"], a["variant_status"]), ("drained", "tie"))
        self.assertIsNone(a["frames"][1]["wait_delta"])
        self.assertEqual(a["frames"][3]["variant"],
                         {"attempts":0, "first_start":None, "win_start":None, "wait_to_win_start":None})

    def test_negative_tail(self):
        result = self.cli(HERE / "examples/arrival-edge.json", -1)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("nonnegative", result.stderr)
