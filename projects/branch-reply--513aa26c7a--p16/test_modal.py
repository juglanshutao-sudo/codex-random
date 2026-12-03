import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from lts import Graph, Invalid, load_graph, read_json, show
from modal import distinguish, satisfy
from solve import compare
from test_protocol import MODELS
from verify import verify

ROOT = MODELS.parent.parent


def translated(left, right):
    cert = compare(left, right)
    verify(left, right, cert)
    return distinguish(left, right, cert)


class ModalTests(unittest.TestCase):
    def test_portable_property_and_partial_repair(self):
        spec, old, partial, fixed = [load_graph(MODELS / f"{name}.json")
                                     for name in ("spec","before","partial","after")]
        phi = translated(spec, old)
        self.assertEqual(phi, read_json(MODELS / "send-property.json")[0])
        for model, expected in [(spec,True), (old,False), (partial,True), (fixed,True)]:
            self.assertEqual(model.initial in satisfy(model, phi)[1], expected)
        self.assertFalse(compare(spec, partial)["equivalent"])
        later = translated(spec, partial)
        self.assertNotIn(partial.initial, satisfy(partial, later)[1])
        self.assertIn(fixed.initial, satisfy(fixed, later)[1])
        self.assertEqual(satisfy(partial, phi, 3)[1], {1})
        self.assertEqual(satisfy(fixed, phi, 3)[1], {1,2})

    def test_box_with_two_defenses_and_missing_action(self):
        # The right graph additionally allows a post-a state with both b and c.
        rows = [[0,"a",1],[0,"a",2],[1,"b",3],[2,"c",3]]
        def model(n, moves):
            return Graph({"initial":0,"states":list(range(n)),"transitions":moves}, "fixture")
        left = model(4,rows)
        right = model(5,rows + [[0,"a",4],[4,"b",3],[4,"c",3]])
        phi = translated(left, right)
        root = phi["nodes"][phi["root"]]
        self.assertEqual(root["op"],"box")
        disjunction = phi["nodes"][root["arg"]]
        self.assertEqual((disjunction["op"], len(disjunction["args"])), ("or",2))
        self.assertIn(0,satisfy(left,phi)[1])
        self.assertNotIn(0,satisfy(right,phi)[1])
        self.assertIn(3,satisfy(right,phi)[1])  # no a successor at the sink

    def test_seeded_counterexamples(self):
        source = ROOT / "evidence/v1-random.jsonl"
        tested = 0
        for row in map(json.loads, source.read_text().splitlines()):
            if row["oracle"]:
                continue
            left, right = (Graph(row[g], g) for g in ("left","right"))
            for a, b in [(left,right),(right,left)]:
                phi = translated(a,b)
                self.assertIn(a.initial, satisfy(a, phi)[1])
                self.assertNotIn(b.initial, satisfy(b, phi)[1])
                tested += 1
        self.assertEqual(tested, 152)

    def test_exact_complex_actions_and_malformed_formulas(self):
        with tempfile.TemporaryDirectory() as tmp:
            left, right, saved = [Path(tmp)/name for name in ("l.json","r.json","f.json")]
            left.write_text('{"initial":0,"states":[0],"transitions":[[0,{"x":0.100000000000000000001},0]]}')
            right.write_text(left.read_text().replace("0001}", "0002}"))
            a, b = load_graph(left), load_graph(right)
            phi = translated(a,b)
            saved.write_text(show(phi))
            phi, _ = read_json(saved)
            self.assertEqual((satisfy(a,phi)[1], satisfy(b,phi)[1]), ({0},set()))
            for edit in ({"root":True},{"nodes":[{"op":"and","args":[0]}]},
                         {"nodes":[{"op":"box","action":"a","arg":-1}]},
                         {"nodes":[{"op":"extra"}]}):
                broken = copy.deepcopy(phi)
                broken.update(edit)
                if "nodes" in edit:
                    broken["root"]=0
                with self.assertRaises(Invalid):
                    satisfy(a,broken)

    def test_cli_reopen_and_bad_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            phi = Path(tmp) / "witness.json"
            def run(*args):
                return subprocess.run([sys.executable,"-B","branch_reply.py",*args], cwd=ROOT,
                                      text=True,capture_output=True)
            def make(name):
                return run("formula",MODELS/"spec.json",MODELS/(name+".json"),
                           MODELS/(name+"-proof.json"),"-o",phi)
            self.assertEqual(make("before").returncode,0)
            for name, expected in [("before",False),("after",True)]:
                proc = run("holds",MODELS/(name+".json"),phi,"--states")
                self.assertEqual(proc.returncode,0)
                self.assertEqual(json.loads(proc.stdout)["holds"],expected)
            self.assertEqual(run("holds",MODELS/"after.json",phi,"--subformula","-1").returncode,2)
            self.assertEqual(make("after").returncode,2)
            orig = phi.read_bytes()
            proc = run("formula",MODELS/"spec.json",MODELS/"before.json",
                       MODELS/"after-proof.json","-o",phi)
            self.assertEqual(proc.returncode,2)
            self.assertEqual(phi.read_bytes(),orig)


if __name__ == "__main__":
    unittest.main(verbosity=2)
