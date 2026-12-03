import json
from pathlib import Path
import subprocess
import sys
import unittest

from loop import evaluate

HERE = Path(__file__).resolve().parent


def example(name):
    return json.loads((HERE / "examples" / f"{name}.json").read_text())


class AlgebraTests(unittest.TestCase):
    def test_first_difference(self):
        r = evaluate(example("first"))
        self.assertTrue(r["same_pairs"])
        self.assertFalse(r["equal"])
        self.assertEqual([s["loops_added"] for s in r["left"]["steps"]], [0, 1])
        self.assertEqual([s["loops_added"] for s in r["right"]["steps"]], [0, 0, 0])

    def test_two_loops_and_four_edge_loop(self):
        for name, lengths in [("two-loops", [2, 2]), ("long-loop", [4])]:
            with self.subTest(name=name):
                r = evaluate(example(name))["left"]
                loops = [w for w in r["steps"][-1]["walks"] if w["kind"] == "loop"]
                self.assertEqual([len(w["edges"]) for w in loops], lengths)
                self.assertEqual(r["exponent"], len(lengths))

    def test_identity_and_sage_power(self):
        r = evaluate({"n": 1, "left": [], "right": [[["B1", "T1"]]]})
        self.assertTrue(r["equal"])
        self.assertEqual(r["left"]["pairs"], [["T1", "B1"]])
        self.assertEqual(evaluate({"n": 2, "left": ["e1"] * 5})["left"]["exponent"], 4)

    def test_noncommuting_order(self):
        r = evaluate({"n": 3, "left": ["e1", "e2"], "right": ["e2", "e1"]})
        self.assertFalse(r["same_pairs"])
        self.assertIn(["T3", "B1"], r["left"]["pairs"])
        self.assertIn(["T1", "B3"], r["right"]["pairs"])

    def test_canonical_order(self):
        r = evaluate({"n": 2, "left": ["e1"], "right": [[["B2", "B1"], ["T2", "T1"]]]})
        self.assertTrue(r["equal"])

    def test_invalid(self):
        for data in (example("crossing"), {"n": 3, "left": ["e3"]}, {"n": True, "left": []},
                     {"n": 1, "left": [[["T1", "T1"]]]}, {"n": 1, "left": [[["T1", 1]]]},
                     {"n": 1, "left": [[]]}, {"n": 2, "left": ["e1"] * 257}, {"n": 0, "left": []},
                     {"n": 2, "left": "e1"}, {"n": 2, "right": []}):
            with self.subTest(data=str(data)[:48]), self.assertRaises(ValueError):
                evaluate(data)

    def test_maximum_width(self):
        r = evaluate({"n": 64, "left": ["e63", "e63"]})["left"]
        self.assertEqual((len(r["pairs"]), r["exponent"]), (64, 1))

    def test_cli_error_and_certificate(self):
        cmd = [sys.executable, "-B", str(HERE / "loop.py"), "--input"]
        bad = subprocess.run([*cmd, str(HERE / "examples/crossing.json")], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("相交", bad.stderr)
        good = subprocess.check_output([*cmd, str(HERE / "examples/first.json"), "--json"], text=True)
        r = json.loads(good)
        w, = [w for w in r["left"]["steps"][1]["walks"] if w["kind"] == "loop"]
        self.assertEqual((w["vertices"], w["edges"]), (["M1", "M2", "M1"], ["U3", "L1"]))


if __name__ == "__main__":
    unittest.main()
