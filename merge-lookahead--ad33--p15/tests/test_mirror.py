import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mirror import BudgetError, Grammar, InputError, Machine


def fixture(name):
    return json.loads((ROOT/"examples"/(name+".json")).read_text())


def analyze(name):
    return Machine(Grammar(fixture(name)))


class TableTests(unittest.TestCase):
    def test_merge_pair_provenance(self):
        m = analyze("classic")
        self.assertEqual(m.conflicts("canonical"), [])
        cells = m.conflicts("lalr")
        self.assertEqual([c["token"] for c in cells], ["d","e"])
        self.assertEqual(cells[0]["state"], cells[1]["state"])
        for cell in cells:
            self.assertEqual([a["value"] for a in cell["actions"]], [5,6])
            self.assertEqual(cell["pairs"][0]["cause"], "merge")
            for a in cell["actions"]:
                for sid,r,d,t in a["sources"]:
                    self.assertIn((r,d,t), m.states[sid])
                    self.assertEqual((r,d,t), (a["value"],1,cell["token"]))
        for i in range(2):
            self.assertEqual(cells[0]["actions"][i]["sources"][0][0],
                             cells[1]["actions"][1-i]["sources"][0][0])

    def test_inherited_shift_reduce(self):
        m = analyze("dangling")
        for mode in ("canonical","lalr"):
            c, = m.conflicts(mode)
            self.assertEqual(c["token"], "else")
            self.assertEqual([a["kind"] for a in c["actions"]], ["reduce","shift"])
            self.assertEqual(c["pairs"][0]["cause"], "canonical")
            self.assertTrue(c["pairs"][0]["shared"])
            with self.assertRaises(InputError):
                m.parse(["other"], mode)

    def test_mixed_cell(self):
        g = fixture("classic")
        g["rules"].extend([["S",["a","C","d"]],["S",["b","C","e"]],["C",["c"]]])
        m = Machine(Grammar(g))
        for c in m.conflicts("lalr"):
            self.assertCountEqual([p["cause"] for p in c["pairs"]], ["merge","merge","canonical"])

    def test_nullable_propagation(self):
        m = analyze("nullable")
        self.assertEqual(m.g.nullable, {"B","C","D"})
        self.assertTrue({(2,0,t) for t in ("b","c","$")} <= m.states[0])
        for mode in ("canonical","lalr"):
            self.assertEqual(m.parse(["a"],mode), dict(accepted=True,reductions=[2,3,6,5,1]))
            self.assertFalse(m.parse([],mode)["accepted"])

    def test_empty_start(self):
        m = Machine(Grammar(dict(start="S", tokens=[], rules=[["S",[]]])))
        self.assertEqual(m.parse([], "lalr"), dict(accepted=True, reductions=[1]))

    def test_arithmetic(self):
        m = analyze("arithmetic")
        for mode in ("canonical","lalr"):
            self.assertEqual(m.parse("n plus n times n".split(),mode)["reductions"], [8,6,3,8,6,8,4,1])
            failed = m.parse(["lp","n"], mode)
            self.assertFalse(failed['accepted'])
            self.assertEqual(failed['position'], 2)
            self.assertIn('rp', failed['expected'])

    def test_invalid(self):
        for field, val in [("start","Q"),("tokens",["$"]),("tokens",["a","a"]),
                           ("rules",[["S",["typo"]]]),("rules",[["S",3]]),
                           ("rules",[["a",[]],["S",["a"]]])]:
            data = fixture("classic")
            data[field] = val
            with self.subTest(field=field,val=val), self.assertRaises(InputError):
                Grammar(data)
        with self.assertRaises(InputError):
            analyze("nullable").parse(["$"], "lalr")

    def test_budgets(self):
        for opts in (dict(max_states=1), dict(max_items=1)):
            with self.assertRaisesRegex(BudgetError, "incomplete analysis.*last fully expanded"):
                Machine(Grammar(fixture("nullable")), **opts)
        with self.assertRaises(BudgetError):
            analyze("nullable").parse(["a"], "canonical", step_limit=1)

    def test_cli(self):
        def run(name, *args, seed="7"):
            return subprocess.run([sys.executable,"-B",str(ROOT/"mirror.py"),
                str(ROOT/"examples"/(name+".json")),*args], env=dict(os.environ,PYTHONHASHSEED=seed),
                capture_output=True,text=True)
        r = run("classic", "--json")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, run("classic","--json",seed="99").stdout)
        self.assertEqual(json.loads(r.stdout)["lalr_states"], 13)
        self.assertEqual(run("classic","--tokens","a","c","d").returncode, 2)
        self.assertEqual(run("classic","--mode","canonical","--tokens","a","c","d").returncode, 0)
        self.assertEqual(run("nullable","--tokens").returncode, 1)
        self.assertEqual(run("nullable","--max-states","1").returncode, 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
