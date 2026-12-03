import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from terms import Invalid, Program
from trail import load, replay, solve

HERE = Path(__file__).resolve().parent


def fixture(name):
    return load(HERE / "examples" / (name + ".json"))


class TrailTests(unittest.TestCase):
    def test_published_overlap_then_unique(self):
        data = fixture("ghc-overlap")
        self.assertEqual(solve(Program(data), {})["tree"]["status"], "ambiguous")
        data["goal"] = "C(Int,Char)"
        program = Program(data)
        self.assertEqual(replay(program, solve(program, {}))["dictionary"], "fixedFirst")

    def test_four_independent_truth_table_rows(self):
        expected = {("Int","Int"): "ambiguous", ("Int","Bool"): "unsatisfied",
                    ("Bool","Int"): "missing", ("Bool","Bool"): "proved"}
        for (a, b), status in expected.items():
            data = fixture("overlap")
            data["goal"] = f"Render(Pair({a},{b}))"
            tree = solve(Program(data), {})["tree"]
            self.assertEqual(tree["status"], status)
            if status == "unsatisfied":
                self.assertEqual(tree["children"][0], {"path": "root.0", "goal": "Tag(Bool)",
                                                       "matches": [], "status": "missing"})

    def test_two_sibling_occurrences_and_local_variable_scopes(self):
        data = fixture("nested")
        data["goal"] = "Eq(Pair(List(Int),List(Int)))"
        p = Program(data)
        result = replay(p, solve(p, {}))
        self.assertEqual((result["nodes"], result["dictionary"]), (5, "eqPair(eqList(eqInt),eqList(eqInt))"))

    def test_guide_both_outcomes_and_unused_path(self):
        p = Program(fixture("overlap"))
        guided = solve(p, {"root":"samePair"})
        self.assertEqual(replay(p, guided)["policy"], "guided")
        self.assertEqual(solve(p, {"root":"leftInt"})["tree"]["children"][0]["status"], "missing")
        for choices in [{"root":"other"}, {"root.1":"samePair"}]:
            with self.assertRaises(Invalid):
                solve(p, choices)

    def test_cycle_reports_ancestor(self):
        node = solve(Program(fixture("cycle")), {})["tree"]["children"][0]["children"][0]
        self.assertEqual((node["status"],node["ancestor"],node["path"]), ("cycle","root","root.0.0"))

    def test_depth_budget_and_growth(self):
        node = solve(Program(fixture("growth")), {}, depth=1)["tree"]
        self.assertEqual(node["children"][0]["children"][0]["status"], "depth_limit")
        for nodes, status in [(4, "node_limit"), (5,"proved")]:
            p = Program(fixture("nested"))
            report = solve(p, {}, nodes=nodes)
            self.assertIn(status, json.dumps(report))

    def test_doubling_hits_term_budget(self):
        data = fixture("growth")
        data["instances"][0]["requires"] = ["Grow(Pair(?a,?a))"]
        result = solve(Program(data), {}, depth=40)
        self.assertIn('"term_limit"', json.dumps(result))

    def test_reject_tampering(self):
        p = Program(fixture("nested"))
        report = solve(p, {})
        for key, value in [("goal","Eq(Bool)"), ("instance","eqInt"), ("children",[]),
                           ("matches",[]), ("bindings",{"?a":"Bool","?b":"Int"}),
                           ("path","root.2"), ("status","missing")]:
            with self.subTest(key=key):
                bad = copy.deepcopy(report)
                bad["tree"][key] = value
                with self.assertRaises(Invalid):
                    replay(p, bad)
        bad = copy.deepcopy(report)
        bad["tree"]["children"].reverse()
        with self.assertRaises(Invalid):
            replay(p, bad)

    def test_input_contract(self):
        cases = [("Eq(?a)", []), ("Eq(Int)", [{"id":"x","head":"Eq(?x)","requires":["Missing(?a)"]}]),
                 ("Eq(Int)", [{"id":"x","head":"Eq(Int(?x))","requires":[]}]),
                 ("Eq(Int)", [{"id":"x","head":"Eq(Int,Bool)","requires":[]}]),
                 ("Eq(Int)", [{"id":"x","head":"Eq(Int)","requires":[]}] * 2),
                 ("Eq((Int))", []), ("Eq(Int) tail", [])]
        for goal, rules in cases:
            with self.subTest(goal=goal,rules=rules), self.assertRaises(Invalid):
                Program({"goal":goal,"instances":rules})

    def test_cli_exits_and_duplicate_fields(self):
        def invoke(*args):
            return subprocess.run([sys.executable, str(HERE / "trail.py"), *map(str,args)],
                                  capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "artifact.json"
            src = HERE / "examples" / "nested.json"
            built = invoke("solve", src)
            self.assertEqual(built.returncode, 0)
            path.write_text(built.stdout)
            self.assertEqual(json.loads(invoke("replay",src,path).stdout)["nodes"],5)
            self.assertEqual(invoke("solve", HERE / "examples" / "cycle.json").returncode,1)
            path.write_text('{"goal":"A(Int)","goal":"B(Int)","instances":[]}')
            invalid = invoke("solve",path)
            self.assertEqual(invalid.returncode, 2)
            self.assertIn("duplicate JSON key",json.loads(invalid.stderr)["error"])


if __name__ == "__main__":
    unittest.main()
