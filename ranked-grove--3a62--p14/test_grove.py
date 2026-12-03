import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from grove import BudgetError, InputError, check_saved, compare, parse, read_json

HERE = Path(__file__).parent
DEMO = read_json(HERE / "examples/assignment.json")
EMPTY = {"states": [], "final": [], "rules": []}


def solve(alphabet, left, right=EMPTY):
    return compare(*parse(dict(alphabet=alphabet, left=left, right=right)))


class GroveTests(unittest.TestCase):
    def test_branch_order_and_missing_propagation(self):
        alpha, machines = parse(DEMO)
        result = compare(alpha, machines)
        w = result["witness"]
        self.assertEqual((w["node_count"], w["edge_height"], w["accepted_by"]), (4, 2, "right"))
        self.assertEqual([r["left"]["reason"] for r in w["nodes"]], ["rule", "rule", "missing-rule", "trap-child"])
        self.assertEqual(w["nodes"][2]["children"], [0, 1])
        self.assertEqual(w["nodes"][2]["right"]["rule_index"], 4)
        self.assertEqual(check_saved(alpha, machines, result)["distinct_subtrees"], 4)

    def test_distinct_subtrees_independent_of_sharing(self):
        alphabet, machines = parse(read_json(HERE / "examples/shared-leaves.json"))
        orig = compare(alphabet, machines)
        split = read_json(HERE / "examples/split-leaves-report.json")
        for report in (orig, split):
            summary = check_saved(alphabet, machines, report)
            self.assertEqual((summary["node_count"], summary["distinct_subtrees"]), (3, 2))
        split["witness"]["nodes"][0]["occurrences"] = 2
        with self.assertRaisesRegex(InputError, "metadata"):
            check_saved(alphabet, machines, split)

    def test_only_constants(self):
        left = dict(states=["NULL"], final=["NULL"], rules=[["c", [], "NULL"]])
        w = solve({"a": 0, "c": 0}, left)["witness"]
        self.assertEqual((w["node_count"], w["edge_height"], w["accepted_by"]), (1, 0, "left"))

    def test_no_ground_terms(self):
        machine = dict(states=["q"], final=["q"], rules=[["grow", ["q"], "q"]])
        for alphabet, left in [({"grow": 1}, machine), ({}, EMPTY)]:
            result = solve(alphabet, left)
            self.assertTrue(result["equivalent"] and result["ground_universe_empty"])
            self.assertEqual(result["unreachable_states"]["left"], left["states"])

    def test_renaming_and_unproductive_loop(self):
        right = copy.deepcopy(DEMO["right"])
        right["rules"].pop()
        result = solve(DEMO["alphabet"], DEMO["left"], right)
        self.assertTrue(result["equivalent"])
        self.assertFalse(result["ground_universe_empty"])
        self.assertEqual(result["unreachable_states"], {"left": ["unused"], "right": []})

    def test_size_beats_height(self):
        left = dict(states=["a", "b", "c", "win"], final=["win"],
                    rules=[["a", [], "a"], ["s", ["a"], "b"], ["s", ["b"], "c"],
                           ["s", ["c"], "win"], ["wide", ["a"] * 4, "win"]])
        w = solve({"a": 0, "s": 1, "wide": 4}, left)["witness"]
        self.assertEqual((w["node_count"], w["edge_height"]), (4, 3))

    def test_repeated_children_are_counted(self):
        states = [str(i) for i in range(21)]
        rules = [["leaf", [], "0"]] + [["fork", [s, s], t] for s, t in zip(states, states[1:])]
        w = solve({"leaf": 0, "fork": 2}, dict(states=states, final=["20"], rules=rules))["witness"]
        self.assertEqual((len(w["nodes"]), w["node_count"], w["edge_height"]), (21, 2**21 - 1, 20))
        self.assertEqual(w["nodes"][0]["occurrences"], 2**20)
        self.assertEqual(sum(n["occurrences"] for n in w["nodes"]), w["node_count"])

    def test_closure_and_sparse_high_rank(self):
        obj = read_json(HERE / "examples/sparse-rank18.json")
        alphabet, machines = parse(obj)
        report = compare(alphabet, machines)
        summary = check_saved(alphabet, machines, report)
        self.assertEqual(summary["settled_pairs"], 3)
        self.assertTrue(summary["double_trap_reachable"])
        self.assertEqual(summary["unreachable_states"]["right"], ["ghost"])
        original = copy.deepcopy(report)
        for key, value in [("closure", report["closure"][:-1]), ("double_trap_reachable", False),
                           ("settled_pairs", True), ("unreachable_states", {})]:
            report = dict(original)
            report[key] = value
            with self.assertRaises(InputError):
                check_saved(alphabet, machines, report)
        obj["right"]["final"].append("Y")
        self.assertEqual(compare(*parse(obj))["witness"]["node_count"], 1)
        obj["right"]["final"].pop()
        obj["left"]["rules"].append(["wide", ["A", "B"] * 9, "A"])
        alphabet, machines = parse(obj)
        different = compare(alphabet, machines)
        summary = check_saved(alphabet, machines, different)
        self.assertEqual((summary["accepted_by"], summary["node_count"]), ("left", 19))
        self.assertEqual(different["witness"]["nodes"][-1]["children"], [0, 1] * 9)

    def test_implicit_trap_without_nontrap_pairs_and_enormous_unused_rank(self):
        for alphabet, bottom in [({}, False), ({"a": 0, "huge": 10**20}, True)]:
            obj = dict(alphabet=alphabet, left=EMPTY, right=EMPTY)
            alpha, machines = parse(obj)
            report = compare(alpha, machines)
            self.assertEqual(report["closure"], [])
            self.assertEqual(check_saved(alpha, machines, report)["double_trap_reachable"], bottom)

    def test_saturated_total_high_rank(self):
        # Avoid false double-trap reachability when a single pair covers every tuple.
        left = dict(states=["q"], rules=[["a", [], "q"], ["f", ["q"] * 19, "q"]], final=["q"])
        alpha, machines = parse(dict(alphabet={"a": 0, "f": 19}, left=left, right=left))
        report = compare(alpha, machines)
        self.assertFalse(check_saved(alpha, machines, report)["double_trap_reachable"])

    def test_tampering(self):
        alphabet, machines = parse(DEMO)
        clean = compare(alphabet, machines)
        for key, value in [("children", [3]), ("occurrences", True),
                           ("right", {"state": "wrong", "reason": "rule", "rule_index": 3})]:
            report = copy.deepcopy(clean)
            report["witness"]["nodes"][-1][key] = value
            with self.assertRaises(InputError):
                check_saved(alphabet, machines, report)

    def test_errors(self):
        for op, args, out in [("ghost", [], "name"), ("assign", [], "name"),
                              ("assign", ["x", "x"], "name"), ("number", [], "x"), ("number", [], "stmt")]:
            obj = copy.deepcopy(DEMO)
            obj["left"]["rules"].append([op, args, out])
            with self.assertRaisesRegex(InputError, r"left.rules\[5\]"):
                parse(obj)
        for bad in [True, -1, "two"]:
            obj = copy.deepcopy(DEMO)
            obj["alphabet"]["assign"] = bad
            with self.assertRaisesRegex(InputError, "alphabet"):
                parse(obj)
        with self.assertRaises(BudgetError):
            compare(*parse(DEMO), budget=1)

    def test_cli_paths_and_exit_status(self):
        cli = [sys.executable, "-B", str(HERE / "grove.py")]
        demo = str(HERE / "examples/assignment.json")
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "out.json"
            run = subprocess.run(cli + ["compare", demo], capture_output=True, check=True)
            report.write_bytes(run.stdout)
            verified = subprocess.check_output(cli + ["replay", demo, str(report)])
            self.assertEqual(json.loads(verified)["node_count"], 4)
            report.write_text('{"left":0,"left":1}')
            bad = subprocess.run(cli + ["compare", str(report)], capture_output=True)
            self.assertEqual(bad.returncode, 2)
            self.assertIn(b"duplicate JSON field", bad.stderr)
            low = subprocess.run(cli + ["compare", demo, "--budget", "1"], capture_output=True)
            self.assertEqual((low.returncode, low.stdout), (3, b""))


if __name__ == "__main__":
    unittest.main()
