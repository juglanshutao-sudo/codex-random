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


def sensitivity_check(probe):
    """Inject a wrong binding into a copied report to check which comparisons detect it."""
    from unittest.mock import patch
    from kernel_replay import Kernel
    from shared_offset import Model, read_spec, replay

    files, steps = read_spec({"files": {"x": "a"}, "steps": [
        {"op": "open", "path": "x", "fd": "first"}, {"op": "open", "path": "x", "fd": "second"}]})
    original = Model.snapshot

    def merged_snapshot(model):
        state = original(model)
        if "d2" in state["descriptions"]:
            state["processes"]["parent"]["second"]["ofd"] = "d1"
            del state["descriptions"]["d2"]
            state["descriptions"]["d1"]["refs"] = 2
        return state

    with patch.object(Model, "snapshot", merged_snapshot), Kernel(files) as kernel:
        return replay(files, steps, kernel, probe)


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

    def test_cumulative_seek_uses_observed_filesystem_limit(self):
        report = self.trace("regressions/cumulative-seek.json")
        self.assertEqual(report["differences"], [])
        domain, rows = report["offset_domain"], report["steps"]
        self.assertEqual(domain["basis"], "scratch-filesystem")
        position = 0
        for row in rows[1:17]:
            if position + (1 << 40) <= domain["maximum"]:
                position += 1 << 40
                expected = {"offset": position}
            else:
                expected = {"error": domain["overflow_error"]}
            self.assertEqual(row["result"], expected)
            self.assertEqual(row["kernel"]["processes"]["parent"]["a"]["offset"], position)
        self.assertEqual(rows[17]["result"], {"hex": "78" if position == 0 else "",
                                            "offset": 1 if position == 0 else position})
        self.assertEqual(rows[-1]["result"], {"hex": "78", "offset": 1})

    def test_repeated_keys_rejected_at_all_depths_and_entry_points(self):
        for name, key in [("duplicate-fields", "x"), ("duplicate-expect", "hex")]:
            path = ROOT / "examples" / "regressions" / (name + ".json")
            for source in ["-", str(path)]:
                with self.subTest(name=name, source=source):
                    run = run_cli(source, "--kernel", "--json", stdin=path.read_text() if source == "-" else None)
                    self.assertEqual(run.returncode, 2)
                    self.assertEqual(run.stdout, "")
                    self.assertIn(f"duplicate JSON key {key!r}", run.stderr)

    def test_real_alias_probe_restores_all_slots(self):
        baseline = self.trace("equal-offsets.json")
        run = run_cli("examples/equal-offsets.json", "--probe-aliases", "--json")
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual(report["differences"], [])
        self.assertEqual([row["kernel"] for row in report["steps"]], [row["kernel"] for row in baseline["steps"]])
        rows = report["steps"]
        self.assertEqual(rows[1]["ofd_probe"]["groups"], [[["parent", "other"]], [["parent", "stream"]]])
        self.assertEqual([len(group) for group in rows[3]["ofd_probe"]["groups"]], [4, 2])
        self.assertEqual([len(group) for group in rows[4]["ofd_probe"]["groups"]], [3, 3])
        for row in rows:
            for experiment in row["ofd_probe"]["experiments"]:
                for obs in experiment["observations"]:
                    self.assertEqual(obs["before"], obs["restored"])

    def test_probe_detects_false_merge_hidden_by_equal_positions(self):
        self.assertEqual(sensitivity_check(False)["differences"], [])
        self.assertEqual(sensitivity_check(True)["differences"], [
            {"step": 2, "source": "kernel", "field": "/ofd_groups",
             "expected": [[["parent", "first"], ["parent", "second"]]],
             "actual": [[["parent", "first"]], [["parent", "second"]]]}])

    def test_stdin_and_empty_trace(self):
        run = run_cli("-", "--kernel", stdin='{"files": {}, "steps": []}')
        self.assertEqual(run.returncode, 0)
        self.assertIn("0 steps | kernel=on | differences=0", run.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
