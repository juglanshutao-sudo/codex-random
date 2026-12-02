"""Check alternative optimal witnesses, including repeated equal subtrees."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from certificate import check_package
from compiler import compile_source


class WitnessTests(unittest.TestCase):
    def test_explain_tied_right(self):
        path = ROOT / "examples/tied-right.json"
        out = subprocess.run([sys.executable, "-B", str(ROOT / "contours.py"), "explain", str(path)],
                             capture_output=True, text=True, check=True).stdout
        self.assertRegex(out, r"(?m)^\s*2\s+1\s+SUB\s+0,1\s+2\s+2\s+2\s+2\s+right$")
        p = json.loads(path.read_text())
        nodes, w = check_package(p)
        self.assertEqual(w["optimal"].end_pc, [1, 0, 2])
        self.assertEqual(w["optimal"].first[-1], "right")
        self.assertEqual(w["left"].first[-1], "left")

    def test_match_occurrences_with_identical_shapes(self):
        p = compile_source("(x-y)/(x-y)")
        # Both source occurrences have the same syntax; only the right one
        # computes y first. RDIV places that occurrence at the front.
        p["optimal"] = [["LOAD","y"],["LOAD","x"],["RSUB"],["LOAD","x"],
                        ["LOAD","y"],["SUB"],["RDIV"]]
        nodes, w = check_package(p)
        self.assertEqual(w["optimal"].first, ["-", "-", "left", "-", "-", "right", "right"])
        self.assertEqual(w["optimal"].end_pc, [3, 4, 5, 1, 0, 2, 6])
