"""Compatibility with V1 receipts and rejection of ambiguous or edited records."""
import copy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from test_ledger import run

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / "evidence" / "release-gate.report.json"


def replay(path, *options):
    return subprocess.run([sys.executable, "-B", str(ROOT / "replay.py"), str(path), *options],
                          text=True, capture_output=True)


class ReviewTests(unittest.TestCase):
    def test_order_accepts_separator_whitespace_only(self):
        case = dict(variables=["x", "y"], left="x", right="y")
        result = run(case, "--order", " y, x  ")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["runs"][0]["order"], ["y", "x"])
        for order in ("y, ,x", "x, x", "y, x,", "y, z", "y x"):
            self.assertEqual(run(case, "--order", order).returncode, 2)

    def test_v1_receipt_and_limited_orders(self):
        self.assertEqual(replay(REPORT).returncode, 0)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "limit.json"
            case = json.loads((ROOT / "examples" / "word-equality.json").read_text())
            result = run(case, "--max-nodes", "100")
            self.assertEqual(result.returncode, 3)
            path.write_text(result.stdout)
            check = replay(path)
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertIn("1 completed, 1 resource-limited", check.stdout)

    def test_edits_report_json_path_and_duplicates(self):
        original = json.loads(REPORT.read_text())
        with TemporaryDirectory() as folder:
            path = Path(folder) / "edited.json"
            for seq, new, address in [
                (["runs", 0, "counterexample", "left"], 0, "counterexample.left"),
                (["runs", 0, "nodes", 0, "suffix_models"], "843", "suffix_models"),
                (["runs", 1, "roots", "left", "id"], 0, "roots.left.id"),
                (["universe_models"], "17", "universe_models"),
            ]:
                record = copy.deepcopy(original)
                node = record
                for ix in seq[:-1]:
                    node = node[ix]
                node[seq[-1]] = new
                path.write_text(json.dumps(record))
                check = replay(path)
                self.assertEqual(check.returncode, 2)
                self.assertIn(address, check.stderr)
            path.write_text(REPORT.read_text().replace('"level": 0', '"level": 5, "level": 0', 1))
            self.assertIn("duplicate", replay(path).stderr)

    def test_witness_substitution_and_count_factors(self):
        w = replay(REPORT, "--run", "1", "--count", "difference")
        self.assertEqual(w.returncode, 0, w.stderr)
        self.assertIn("saved witness", w.stdout)
        self.assertIn("L=0 R=1 XOR=1", w.stdout)
        self.assertIn("free before root: 1", w.stdout)
        self.assertIn("= 4 models", w.stdout)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "values.json"
            vals = dict(logged=False, complete=True, signed=False, waiver=True)
            path.write_text(json.dumps(vals))
            r = replay(REPORT, "--run", "2", "--assignment", str(path))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("L=1 R=1 XOR=0", r.stdout)
            self.assertIn("waiver=1", r.stdout)
            self.assertIn("difference path:", r.stdout)
            for bad in ({**vals, "signed": 2}, {"logged": False}, {**vals, "typo": False}):
                path.write_text(json.dumps(bad))
                reject = replay(REPORT, "--assignment", str(path))
                self.assertEqual(reject.returncode, 2)
                self.assertFalse(reject.stdout)

    def test_empty_universe_count_and_limited_graph_replay(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "case.json"
            assignment = Path(folder) / "row.json"
            assignment.write_text("{}")
            path.write_text(run(dict(variables=[], left="1", right="1")).stdout)
            r = replay(path, "--assignment", str(assignment), "--count", "left")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("L=1 R=1 XOR=0", r.stdout)
            self.assertIn("= 1 models", r.stdout)
            path.write_text(run(dict(variables=["x"], left="x", right="0"), "--max-nodes", "0").stdout)
            assignment.write_text('{"x": true}')
            r = replay(path, "--assignment", str(assignment))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("L=1 R=0 XOR=1", r.stdout)
            self.assertIn("graph unavailable", r.stdout)
            self.assertEqual(replay(path, "--run", "0").returncode, 2)


if __name__ == "__main__":
    unittest.main()
