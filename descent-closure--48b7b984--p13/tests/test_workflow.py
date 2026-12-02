"""Regression tests with both public commands and a full-pair independent oracle."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import json
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from certificate import analyze
from graph import Graph, closure
from language import InputError, load_json, simulate, validate
from verify import verify
from v0_probe import relation, saturate


class Workflow(unittest.TestCase):
    def fixture(self, name):
        p = load_json(ROOT/"samples"/(name+".json"), 100000)
        return p,validate(p)

    def cli(self, *args, code=0):
        proc = subprocess.run([sys.executable,"-B","descent.py",*args],cwd=ROOT,
                              text=True,capture_output=True)
        self.assertEqual(proc.returncode,code,proc.stderr)
        return json.loads(proc.stdout if code == 0 else proc.stderr)

    def test_public_commands_and_serialized_outputs(self):
        for c in json.loads((ROOT/"evidence/acceptance-cases.json").read_text()):
            if "analysis" not in c:
                continue
            args = ["analyze",c["input"]]
            if "budget" in c:
                args.extend(["--budget",str(c["budget"])])
            invalid = c["analysis"] == "invalid-input"
            cert = self.cli(*args, code=2 if invalid else 0)
            self.assertEqual(cert["status"],c["analysis"])
            if invalid:
                self.assertIn("f#1",cert["error"])
                continue
            with tempfile.NamedTemporaryFile(mode="w",suffix=".json") as out:
                json.dump(cert,out)
                out.flush()
                result = self.cli("verify",c["input"],out.name)
                self.assertEqual(result["status"],c["analysis"])
                self.assertEqual(result["complete"],c["analysis"] != "resource-limit")
                if cert["witness"]:
                    detail = self.cli("explain",c["input"],out.name,str(cert["witness"]["node"]))
                    self.assertEqual(detail["path"],cert["witness"]["path"])
            for name,values,value in c.get("runs",[]):
                run = self.cli("run",c["input"], name,"--args",json.dumps(values))
                self.assertEqual((run["status"],run["value"]),("returned",value))

    def test_independent_mutual_graphs(self):
        rng = random.Random(37)
        for _ in range(100):
            edges = {}
            widths = {"a":rng.randrange(3),"b":rng.randrange(3)}
            for i in range(4):
                a,b = rng.choices(list(widths),k=2)
                rows = tuple("".join(rng.choices(".=<",k=widths[b])) for _ in range(widths[a]))
                edges[str(i)] = Graph(a,b,rows)
            nodes,omitted = closure(edges,widths,2048)
            self.assertIsNone(omitted)
            self.assertEqual({relation(g) for g,_,_ in nodes},saturate(edges))

    def test_nat_equal_all_pairs(self):
        _, fs = self.fixture("nat-eq")
        for a,b in product(range(10),repeat=2):
            self.assertEqual(simulate(fs,"equal",[a,b],[],12)["value"],int(a==b))

    def test_exact_budget_and_below(self):
        p,f = self.fixture("weave")
        for budget in range(1,15):
            cert = analyze(p,f,budget)
            result = verify(p,f,cert)
            self.assertEqual(result["complete"],budget >= 13)
            self.assertEqual(result["nodes"],min(budget,13))

    def test_zero_arity_and_arbitrary_assignment(self):
        p,f = self.fixture("choice")
        self.assertEqual(verify(p,f,analyze(p,f,10))["status"],"proved")
        run = simulate(f,"draw",[],[3],6)
        self.assertEqual((run["value"],run["choices_consumed"],len(run["trace"])),(0,1,5))
        self.assertEqual(simulate(f,"draw",[],[],6)["status"],"choice-required")
        self.assertEqual(simulate(f,"draw",[],[3],1)["next_args"],[3])
        loop = {"functions":{"f":{"params":[],"rules":[{"when":{},"call":"f","args":[]}]}}}
        fs = validate(loop)
        cert = analyze(loop,fs,1)
        self.assertEqual(verify(loop,fs,cert)["status"],"criterion-unproved")
        self.assertEqual(cert["table"][0]["rows"],[])

    def test_zero_rules_for_closure_and_bounded_loop(self):
        ret = {"functions":{"f":{"params":[],"rules":[{"when":{},"return":1}]}}}
        fs = validate(ret)
        self.assertEqual(verify(ret,fs,analyze(ret,fs,1))["nodes"],0)
        _,fs = self.fixture("parallel")
        run = simulate(fs,"count",[1],[],6)
        self.assertEqual(run["status"],"step-limit")
        self.assertEqual(run["next_args"],[0])
        self.assertEqual(len(run["trace"]),6)

    def test_tampering(self):
        p,f = self.fixture("weave")
        original = analyze(p,f,256)
        for mutate in [
            lambda c:c["table"].pop(),
            lambda c:c["table"][0]["rows"].__setitem__(0,"<<"),
            lambda c:c["table"][0].update(prefix=0),
            lambda c:c["table"][4].update(prefix=False),
            lambda c:c["generators"].pop(next(iter(c["generators"]))),
            lambda c:c["idempotents"][0]["strict_diagonal"].clear(),
            lambda c:c.update(witness={"node":0,"path":[]}),
            lambda c:c.update(status="criterion-unproved"),
            lambda c:c.update(program_sha256="0"*64),
            lambda c:c.update(budget=True),
        ]:
            broken = deepcopy(original)
            mutate(broken)
            with self.assertRaises(InputError):
                verify(p,f,broken)
        low = analyze(p,f,1)
        low.update(omitted=None,status="proved")
        with self.assertRaises(InputError):
            verify(p,f,low)

    def test_invalid_programs(self):
        p,_ = self.fixture("nat-eq")
        for mutate in [
            lambda b:b["params"].append("left"),
            lambda b:b["rules"][-1].update(when={"left":"pos"}),
            lambda b:b["rules"][1].update(call="missing"),
            lambda b:b["rules"][1].update(args=[]),
            lambda b:b["rules"][1].update(when={"x":"zero"}),
            lambda b:b["rules"][1].update(when={"left":"zero","right":"pos"}),
            lambda b:b["rules"][0].update({"return":True}),
            lambda b:b["rules"][0].update({"return":{"any":1}}),
        ]:
            data = deepcopy(p)
            mutate(data["functions"]["equal"])
            with self.assertRaises(InputError):
                validate(data)
        with tempfile.NamedTemporaryFile() as out:
            out.write(b'{"functions":{},"functions":{}}')
            out.flush()
            self.assertIn("duplicate",self.cli("analyze",out.name,code=2)["error"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
