from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from check import verify
from data import instance
from place import place


class Contract(unittest.TestCase):
    def setUp(self):
        self.obj = json.loads((BASE / "examples/yard.json").read_text())
        self.report = place(self.obj)

    def test_golden_file(self):
        self.assertEqual(self.report, json.loads((BASE / "examples/yard.trace.json").read_text()))
        self.assertEqual(verify(self.obj, self.report)["relocations"], 3)

    def test_tampered_traces(self):
        edits = [
            (("failure", "component", "keys"), ["A", "bolt", "overflow"]),
            (("failure", "component", "slots"), [0, 1]),
            (("failure", "component", "deficit"), True),
            (("steps", 3, "moves", 0, "from"), 1),
            (("steps", 3, "moves"), []),
            (("steps", 0, "to"), False),
            (("unattempted",), []),
            (("table", 0, "slot"), False),
        ]
        for path, value in edits:
            with self.subTest(path=path):
                report = deepcopy(self.report)
                parent = report
                for index in path[:-1]:
                    parent = parent[index]
                parent[path[-1]] = value
                with self.assertRaises(ValueError):
                    verify(self.obj, report)

    def test_oversized_witness(self):
        witness = self.report["failure"]["component"]
        witness["slots"].append(5)
        witness["keys"].append("remote")
        with self.assertRaisesRegex(ValueError, "不连通"):
            verify(self.obj, self.report)

    def test_truncated_component(self):
        witness = self.report["failure"]["component"]
        witness["slots"] = [0, 1]
        witness["keys"] = ["A", "bolt", "overflow"]
        with self.assertRaisesRegex(ValueError, "同分量"):
            verify(self.obj, self.report)

    def test_suboptimal_but_legal(self):
        obj = {"slots": 3, "keys": [{"id": "x", "at": [0, 1]}, {"id": "y", "at": [0, 2]}]}
        report = place(obj)
        report["steps"][-1] = {"key": "y", "moves": [{"key": "x", "from": 0, "to": 1}], "to": 0}
        report["table"] = [{"slot": 0, "key": "y"}, {"slot": 1, "key": "x"}]
        with self.assertRaisesRegex(ValueError, "最短"):
            verify(obj, report)

    def test_empty_and_invalid(self):
        self.assertEqual(verify({"slots": 0, "keys": []}, place({"slots": 0, "keys": []}))["inserted"], 0)
        for obj in [{"slots": True, "keys": []}, {"slots": 1, "keys": [{"id": "x", "at": [0, 1]}]},
                    {"slots": 8, "keys": self.obj["keys"] * 2}]:
            with self.assertRaises(ValueError):
                instance(obj)

    def test_cli(self):
        for cmd in ["check", "replay"]:
            p = subprocess.run([sys.executable, "-B", "run.py", cmd, "examples/yard.json",
                                "examples/yard.trace.json"], cwd=BASE, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
        p = subprocess.run([sys.executable, "-B", "run.py", "place", "-"], cwd=BASE,
                           input='{"slots":0,"keys":[],"slots":1}', capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, "")
        self.assertIn("重复", p.stderr)


if __name__ == "__main__":
    unittest.main()
