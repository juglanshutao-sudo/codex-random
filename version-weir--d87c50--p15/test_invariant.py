import json
from pathlib import Path
import subprocess
import sys
import unittest

from scenario import load
from weir import analyze


class SerialInvariantTest(unittest.TestCase):
    def test_each_serial_commit_contains_witness_and_final_label(self):
        path = Path(__file__).parent / "examples" / "transient.json"
        output = subprocess.check_output([sys.executable, "-B", "replay.py", "--json", str(path)])
        data = json.loads(output)
        self.assertEqual(len(data["matching_serial_orders"]), 2)
        first, last = data["serial"]
        self.assertTrue(all(s["initial_invariant"]["holds"] and s["final_invariant"]["holds"]
                            and s["invariant"] == s["final_invariant"] for s in (first, last)))
        self.assertEqual([e["invariant"]["holds"] for e in first["commits"]], [False, True])
        self.assertEqual([e["invariant"]["holds"] for e in last["commits"]], [True, True])
        event = first["commits"][0]
        self.assertEqual((event["step"], event["tx"], event["version"], event["writes"]),
                         (3, "down", 1, {"x": 0}))
        self.assertEqual(event["invariant"]["terms"], {"x": 0, "y": 0})
        report = subprocess.check_output([sys.executable, "-B", "replay.py", str(path)], text=True)
        self.assertIn("final invariant True", report)
        self.assertIn("x=0, y=0 → sum 0, required ≥ 1 (violated)", report)

    def test_no_commits_still_checks_initial_and_final_state(self):
        with open("examples/transient.json", "rb") as f:
            c = load(f)
        c["invariant"]["at_least"] = 3
        c["schedule"] = [[n, a] for n in c["transactions"] for a in ["begin", "abort"]]
        replay, = analyze(c)["serial"]
        self.assertEqual(replay["commits"], [])
        self.assertFalse(replay["initial_invariant"]["holds"])
        self.assertFalse(replay["final_invariant"]["holds"])
