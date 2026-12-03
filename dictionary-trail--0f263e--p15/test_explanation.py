import copy
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

from explanation import explain
from terms import Invalid, Program
from test_trail import HERE, fixture
from trail import load, replay, solve


def cli(*argv):
    return subprocess.run([sys.executable, "-B", str(HERE / "trail.py"), *map(str,argv)],
                          cwd=HERE, text=True, capture_output=True)


class Explanation(unittest.TestCase):
    def test_reproduce_both_branches_from_generated_commands(self):
        src = "examples/generality.json"
        raw = cli("explain",src)
        self.assertEqual(raw.returncode,0)
        self.assertIn("specific is strictly more specific than generic", raw.stdout)
        self.assertIn("?x = Int at head.0.0, but head.0.1 contains Bool", raw.stdout)
        self.assertIn("head.0 needs List/1, found Pair/2",raw.stdout)
        commands = [shlex.split(line)[2:] for line in raw.stdout.splitlines()
                    if line.strip().startswith("python3 ")]
        runs = [cli(*cmd) for cmd in commands]
        self.assertEqual([r.returncode for r in runs],[1,0])
        success = json.loads(runs[1].stdout)
        self.assertEqual(replay(Program(fixture("generality")),success)["dictionary"],"specific")
        focus = cli("explain",src,"--select","root=generic","--at","root.1")
        self.assertIn("Label(Bool)  [missing]", focus.stdout)

    def test_incomparable_and_alpha_equivalent_heads(self):
        p = Program({"goal":"C(Int,Bool)", "instances":[
            {"id":name,"head":head,"requires":[]} for name,head in
            [("a","C(Int,?x)"),("b","C(?x,Bool)"),("c","C(Int,?y)")]]})
        report = explain(p,"p.json",solve(p,{}),"root")
        self.assertIn("a and b are incomparable", report)
        self.assertIn("a and c are equivalent up to variable renaming", report)

    def test_explain_verified_deep_child_and_reject_tampered_sibling(self):
        src = HERE / "examples/nested.json"
        proof = HERE / "demo/nested.proof.json"
        ok = cli("explain",src,"--proof",proof,"--at","root.0.0")
        self.assertEqual(ok.returncode,0)
        self.assertIn("Verified complete dictionary: eqPair(eqList(eqInt),eqList(eqBool))", ok.stdout)
        bad = load(proof)
        bad["tree"]["children"][1]["goal"] = "Eq(Int)"
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "bad.json"
            file.write_text(json.dumps(bad))
            rejected = cli("explain",src,"--proof",file,"--at","root.0.0")
            self.assertEqual(rejected.returncode,2)
            self.assertIn("root.1",rejected.stderr)

    def test_choice_path_validation_and_nested_reproduction(self):
        src = "examples/recursive.json"
        cmd = cli("explain",src,"--select","root=wrap","--select","root.0=end","--at","root.0")
        branches = [shlex.split(line)[2:] for line in cmd.stdout.splitlines()
                    if line.strip().startswith("python3 ")]
        self.assertEqual([cli(*args).returncode for args in branches],[0,1])
        for flags in [("--at","root.0"),("--select","root=end","--select","root=wrap")]:
            self.assertEqual(cli("explain",src,*flags).returncode,2)
