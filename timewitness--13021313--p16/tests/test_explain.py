from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from formats import Invalid, network_from
from replay import verify
from temporal import solve, explain


class BoundTests(unittest.TestCase):
    def setUp(self):
        self.data = network_from(ROOT / "examples/parallel.json")

    def test_all_endpoints_and_rays(self):
        windows = solve(self.data)["windows"]
        for event in self.data["events"]:
            for side in ("min", "max"):
                r = explain(self.data, event, side)
                verify(self.data, r)
                self.assertEqual(r["value"], windows[event][side])
                if r["value"] is None:
                    # Exercise the constructive ray at large magnitude.
                    shift = 10**80 if side == "max" else -(10**80)
                    moved = {v: t + (0 if v in r["cut"] else shift)
                             for v, t in r["schedule"].items()}
                    for row in self.data["constraints"]:
                        delta = moved[row["to"]] - moved[row["from"]]
                        self.assertTrue(row["min"] is None or row["min"] <= delta)
                        self.assertTrue(row["max"] is None or row["max"] >= delta)
                elif event == "dock":
                    self.assertEqual(r["path"], [])
                    self.assertEqual(r["sum"], 0)
                else:
                    self.assertEqual(r["schedule"][event], r["value"])

    def test_parallel_opposite_sides(self):
        upper = explain(self.data, "proof", "max")
        lower = explain(self.data, "proof", "min")
        self.assertEqual([(a["label"], a["side"]) for a in upper["path"]],
                         [("arrival", "max"), ("plate", "min")])
        self.assertEqual([(a["label"], a["side"]) for a in lower["path"]],
                         [("plate", "max"), ("arrival", "min")])
        self.assertEqual((lower["value"], upper["value"]), (-1, 9))
        self.data["constraints"].reverse()
        self.assertEqual(upper, explain(self.data, "proof", "max"))

    def test_reject_forged_paths(self):
        ref = explain(self.data, "proof", "max")
        for key, bad in (("side", "min"), ("sum", True), ("value", 8), ("event", "press"),
                         ("path", "arrival"), ("path", []), ("path", ref["path"][::-1])):
            with self.subTest(key=key), self.assertRaises(Invalid):
                verify(self.data, dict(ref, **{key: bad}))
        fake = deepcopy(ref)
        fake["path"][0].update(label="backup-slot", weight=20)
        fake.update(value=17, sum=17)
        with self.assertRaisesRegex(Invalid, "attain"):
            verify(self.data, fake)
        fake = deepcopy(ref)
        fake["path"][1]["side"] = "max"
        with self.assertRaises(Invalid):
            verify(self.data, fake)
        fake = deepcopy(ref)
        fake["schedule"]["press"] = 200
        with self.assertRaisesRegex(Invalid, "violates"):
            verify(self.data, fake)

    def test_reject_forged_cuts(self):
        ref = explain(self.data, "archive", "max")
        for cut in (["dock"], ["proof"], ["dock", "archive"], ["dock", "dock"], [False],
                    {"dock": True}, ["dock", "bogus"]):
            with self.subTest(cut=cut), self.assertRaises(Invalid):
                verify(self.data, dict(ref, cut=cut))
        with self.assertRaises(Invalid):
            verify(self.data, dict(ref, side="min"))
        with self.assertRaises(Invalid):
            verify(self.data, dict(ref, event=["archive"]))

    def test_cli_and_conflict(self):
        with tempfile.TemporaryDirectory() as work:
            out = Path(work) / "bound.json"
            fixture = ROOT / "examples/parallel.json"
            def run(*args):
                return subprocess.run([sys.executable, "-B", ROOT / "timewitness.py", *args],
                                      capture_output=True, text=True)
            r = run("explain", fixture, "proof", "min")
            self.assertEqual(r.returncode, 0)
            out.write_text(r.stdout)
            self.assertTrue(json.loads(run("verify", fixture, out).stdout)["verified"])
            for target, side in (("wrong", "min"), ("proof", "bad")):
                bad = run("explain", fixture, target, side)
                self.assertEqual(bad.returncode, 2)
                self.assertNotIn("Traceback", bad.stderr)
            conflict = ROOT / "examples/v0-cycle.json"
            for side in ("min", "max"):
                r = run("explain", conflict, "desk", side)
                self.assertEqual(json.loads(r.stdout)["status"], "infeasible")
                out.write_text(r.stdout)
                self.assertEqual(run("verify", conflict, out).returncode, 0)
