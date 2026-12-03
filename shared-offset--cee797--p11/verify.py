"""Integration checks through the public CLI; run with python3 verify.py."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run_cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", str(ROOT / "shared_offset.py"), *args],
                          input=stdin, capture_output=True, text=True, cwd=ROOT, timeout=15)


class Verify(unittest.TestCase):
    def trace(self, path, *, kernel=True, status=0):
        args = ["examples/" + path, "--json"]
        if kernel:
            args.append("--kernel")
        run = run_cli(*args)
        self.assertEqual(run.returncode, status, run.stderr + run.stdout[-1500:])
        return json.loads(run.stdout)

    def test_family_model_and_os(self):
        model = self.trace("family.json", kernel=False)
        report = self.trace("family.json")
        self.assertEqual(report["differences"], [])
        self.assertEqual([{k: v for k, v in row.items() if k != "kernel"} for row in report["steps"]],
                         model["steps"])
        rows = report["steps"]
        self.assertTrue(rows[1]["processes"]["parent"]["src"]["cloexec"])
        self.assertEqual(rows[4]["descriptions"]["d1"]["refs"], 4)
        self.assertFalse(rows[8]["kernel"]["processes"]["parent"]["alias"]["cloexec"])
        self.assertTrue(rows[8]["kernel"]["processes"]["child"]["alias"]["cloexec"])
        self.assertEqual(rows[15]["descriptions"]["d1"]["refs"], 1)
        self.assertNotIn("d1", rows[16]["descriptions"])
        self.assertEqual(rows[17]["descriptions"], {"d4": {"path": "letters", "offset": 2, "refs": 3}})

    def test_boundaries_siblings_and_grandchild(self):
        report = self.trace("boundaries.json")
        self.assertEqual(report["differences"], [])
        rows = report["steps"]
        self.assertTrue(rows[3]["kernel"]["processes"]["parent"]["x"]["cloexec"])
        self.assertFalse(rows[7]["kernel"]["processes"]["parent"]["z"]["cloexec"])
        self.assertFalse(rows[8]["kernel"]["processes"]["parent"]["x"]["cloexec"])
        self.assertEqual(rows[11]["descriptions"]["d2"]["refs"], 12)
        self.assertEqual(rows[19]["kernel"]["processes"]["AA"]["y"], {"cloexec": True, "offset": 1})
        self.assertEqual(rows[19]["kernel"]["processes"]["A"]["y"], {"cloexec": False, "offset": 1})
        self.assertEqual(rows[-1]["descriptions"]["d2"]["refs"], 11)

    def test_wrong_expectation_reproducible(self):
        report = self.trace("disputed-offset.json", status=1)
        self.assertEqual(report["differences"], [
            {"step": 4, "source": "expect", "field": "/hex", "expected": "00", "actual": "ff"},
            {"step": 4, "source": "expect", "field": "/offset", "expected": 1, "actual": 2}])
        self.assertEqual(report["steps"][-1]["kernel"]["result"], {"hex": "ff", "offset": 2})

    def test_input_errors_are_located(self):
        for step in [
            {"op": "read", "fd": "x", "count": -1},
            {"op": "fork", "child": "parent"},
            {"op": "seek", "fd": "x", "whence": "here", "offset": 0},
            {"op": "close", "p": "missing", "fd": "x"},
            {"op": "close", "fd": "x", "typo": True}
        ]:
            with self.subTest(step=step):
                run = run_cli("-", "--kernel", stdin=json.dumps({"files": {}, "steps": [step]}))
                self.assertEqual(run.returncode, 2)
                self.assertIn("step 1", run.stderr)
                self.assertEqual(run.stdout, "")

    def test_stdin_and_empty_trace(self):
        run = run_cli("-", "--kernel", stdin='{"files": {}, "steps": []}')
        self.assertEqual(run.returncode, 0)
        self.assertIn("0 steps | kernel=on | differences=0", run.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
