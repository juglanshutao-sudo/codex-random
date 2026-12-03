import copy
import json
from pathlib import Path
import tempfile
import unittest

import crossing
from test_crossing import ROOT, cli
from test_witness import sample


def report_for(raw):
    return json.loads(json.dumps(crossing.solve(crossing.parse(raw))))


class EmptyProof(unittest.TestCase):
    def test_negative_cli_and_omitted_component(self):
        raw = sample("empty")
        report = report_for(raw)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "report.json"
            path.write_text(json.dumps(report))
            result = cli("replay", "examples/empty.json", str(path))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Verified empty intersection", result.stdout)
            del report["components"][0]
            report["reachable_states"] -= 1
            path.write_text(json.dumps(report))
            result = cli("replay", "examples/empty.json", str(path))
            self.assertEqual(result.returncode, 2)
            self.assertIn("omits reachable", result.stderr)

    def test_marks_cyclicity_counts_and_classification(self):
        raw = sample("empty")
        problem = crossing.parse(raw)
        for field, replacement in (("left_marks", []), ("cyclic", False),
                                   ("excluded_by", ["no cycle"]), ("states", [["fake", "fake"]])):
            report = report_for(raw)
            comp = next(c for c in report["components"] if c["states"] == [["A", "A"]])
            comp[field] = replacement
            with self.subTest(field=field), self.assertRaises(ValueError):
                crossing.verify_empty(problem, report)
        for field in ("reachable_edges", "reachable_states"):
            report = report_for(raw)
            report[field] = True
            with self.assertRaises(ValueError):
                crossing.verify_empty(problem, report)

    def test_detect_split_and_merge(self):
        states = ["s", "t", "u"]
        machine = dict(states=states, initial=["s"], accepting=[], transitions=[
            ["s","x","t"], ["t","x","s"], ["t","y","u"]])
        raw = dict(alphabet=["x","y"], left=machine, right=machine)
        problem = crossing.parse(raw)
        report = report_for(raw)
        group = next(c for c in report["components"] if len(c["states"]) == 2)
        duplicate = copy.deepcopy(group)
        duplicate["states"] = [group["states"].pop()]
        group["cyclic"] = duplicate["cyclic"] = False
        group["excluded_by"].insert(0, "no cycle")
        duplicate["excluded_by"].insert(0, "no cycle")
        report["components"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "maximal"):
            crossing.verify_empty(problem, report)
        report = report_for(raw)
        a,b = report["components"]
        a["states"].extend(b["states"])
        report["components"].remove(b)
        with self.assertRaisesRegex(ValueError, "strongly connected"):
            crossing.verify_empty(problem, report)

    def test_unreachable_accepting_cycle_and_long_chain(self):
        states = [str(n) for n in range(1400)]
        machine = dict(states=states + ["island"], initial=states[:1], accepting=["island"],
                       transitions=[[u,"x",v] for u,v in zip(states,states[1:])] +
                                   [["island","x","island"]])
        raw = dict(alphabet=["x"], left=machine, right=machine)
        problem = crossing.parse(raw)
        report = report_for(raw)
        crossing.verify_empty(problem, report)
        report["components"][0]["states"].append(["island","island"])
        with self.assertRaisesRegex(ValueError, "unreachable"):
            crossing.verify_empty(problem, report)

    def test_false_negative_cannot_drop_positive_witness(self):
        raw = sample("alternating")
        report = report_for(raw)
        del report["witness"]
        report["verdict"] = "empty"
        with self.assertRaisesRegex(ValueError, "accepting cycle"):
            crossing.verify_empty(crossing.parse(raw), report)
