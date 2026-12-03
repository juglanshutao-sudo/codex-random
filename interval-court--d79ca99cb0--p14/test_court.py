import json
from itertools import combinations, product
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import allen
import court


HERE = Path(__file__).resolve().parent


def network(labels, claims):
    return {"intervals": labels, "constraints": [
        {"id": f"row-{n}", "left": left, "right": right, "allow": allow}
        for n, (left, right, allow) in enumerate(claims)]}


def independent_label(a, b):
    a0, a1 = a
    b0, b1 = b
    if a0 == b0:
        return "s" if a1 < b1 else "eq" if a1 == b1 else "si"
    if a0 < b0:
        if a1 < b0:
            return "p"
        if a1 == b0:
            return "m"
        return "o" if a1 < b1 else "fi" if a1 == b1 else "di"
    if a0 > b1:
        return "pi"
    if a0 == b1:
        return "mi"
    return "d" if a1 < b1 else "f" if a1 == b1 else "oi"


def fixture(name):
    return json.loads((HERE / "examples" / name).read_text())


def run(*args, stdin=None):
    return subprocess.run([sys.executable, str(HERE / "court.py"), *map(str, args)],
                          input=stdin, text=True, capture_output=True, check=False)


class AlgebraTests(unittest.TestCase):
    def test_all_169_composition_cells_and_2197_triples(self):
        spans = list(combinations(range(6), 2))
        observed = {(a, b): set() for a, b in product(allen.LABELS, repeat=2)}
        for x, y, z in product(spans, repeat=3):
            observed[independent_label(x,y), independent_label(y,z)].add(independent_label(x,z))
        for (ab, bc), allowed in observed.items():
            self.assertEqual(allowed, set(allen.names(allen.compose(allen.BIT[ab], allen.BIT[bc]))))
            for ac in allen.LABELS:
                doc = network(["A","B","C"], [("A","B",[ab]), ("B","C",[bc]), ("A","C",[ac])])
                answer = allen.evaluate(doc)
                self.assertEqual(answer["status"], "sat" if ac in allowed else "unsat")
                if ac in allowed:
                    self.assertEqual(independent_label(answer["model"]["A"], answer["model"]["C"]), ac)

    def test_four_interval_oracle_on_seeded_disjunctions(self):
        pairs = list(combinations(range(4),2))
        spans = list(combinations(range(8),2))
        pair_label = {(a,b): independent_label(a,b) for a,b in product(spans,repeat=2)}
        worlds = set(tuple(pair_label[vals[i], vals[j]] for i,j in pairs)
                     for vals in product(spans, repeat=4))
        self.assertEqual(len(worlds),23917)
        # A bitset per pair and relation makes checking many disjunctions cheap.
        lookup = [{key:0 for key in allen.LABELS} for _ in pairs]
        for signature, world in enumerate(worlds):
            for index, atom in enumerate(world):
                lookup[index][atom] |= 1 << signature
        gen = random.Random(281)
        totals = {"sat":0,"unsat":0}
        labels = list("ABCD")
        for trial in range(300):
            options = [gen.sample(allen.LABELS, gen.randint(1,6)) for _ in pairs]
            claims = [(labels[i],labels[j],opts) for (i,j),opts in zip(pairs, options)]
            doc = network(labels, claims)
            possible = (1 << len(worlds))-1
            for index, opts in enumerate(options):
                possible &= sum(lookup[index][v] for v in opts)
            status = "sat" if possible else "unsat"
            totals[status] += 1
            answer = allen.evaluate(doc)
            self.assertEqual(answer["status"],status, trial)
            if possible:
                model=answer["model"]
                self.assertTrue(all(independent_label(model[a],model[b]) in opts for a,b,opts in claims))
        self.assertTrue(all(totals.values()))

    def test_nonempty_closure_can_be_impossible_and_budget_is_exact(self):
        doc = fixture("closed-trap.json")
        closed = allen.evaluate(doc,propagate_only=True)
        self.assertEqual(closed["status"],"path_consistent")
        self.assertTrue(all(edge["allow"] for edge in closed["pairs"]))
        solved = allen.evaluate(doc)
        self.assertEqual(solved["status"],"unsat")
        limit = solved["search"]["nodes"]
        for b in (0,1,limit-1):
            answer = allen.evaluate(doc,b)
            self.assertEqual(answer["status"],"unknown")
            self.assertEqual(answer["search"]["nodes"],b)
        self.assertEqual(allen.evaluate(doc,limit)["status"],"unsat")

    def test_intersection_direction_self_empty_and_unconstrained(self):
        doc = network(["A","B"],[("A","B",["p","m"]),("B","A",["mi"])])
        self.assertEqual(allen.evaluate(doc)["pairs"][0]["allow"], ["m"])
        doc["constraints"][1]["allow"]=["m"]
        self.assertEqual(allen.evaluate(doc,0)["conflict"]["claim_ids"],["row-0","row-1"])
        for opts in ([],["p"]):
            self.assertEqual(allen.evaluate(network(["a"],[("a","a",opts)]),0)["status"],"unsat")
        labels = [str(i) for i in range(32)]
        self.assertEqual(len(allen.evaluate(network(labels,[]),1)["model"]),32)
        self.assertEqual(allen.evaluate(network(["a"],[("a","a",["m","eq"])]),1)["status"], "sat")

    def test_path_conflict_terms(self):
        conflict = allen.evaluate(fixture("impossible-log.json"),0)["conflict"]
        self.assertEqual(conflict["kind"],"empty_path")
        implied = allen.compose(allen.label_mask(conflict["left_via"]),allen.label_mask(conflict["via_right"]))
        self.assertFalse(implied & allen.label_mask(conflict["prior"]))


class CliTests(unittest.TestCase):
    def test_saved_model_replay_tampering_and_atomic_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"witness.json"
            net = HERE/"examples"/"dispatch.json"
            self.assertEqual(run("solve",net,"-o",path).returncode,0)
            self.assertTrue(json.loads(run("verify",net,path).stdout)["valid"])
            report=json.loads(path.read_text())
            report["model"]["briefing"] = [50,51]
            path.write_text(json.dumps(report))
            check = run("verify",net,path)
            self.assertEqual(check.returncode,1)
            self.assertFalse(json.loads(check.stdout)["valid"])
            previous=path.read_bytes()
            self.assertEqual(run("solve","-","-o",path,stdin="{").returncode,2)
            self.assertEqual(path.read_bytes(),previous)
            with mock.patch("court.os.replace",side_effect=OSError("injected write failure")):
                with self.assertRaises(OSError):
                    court.write_result(path, {"x":1}, [])
            self.assertEqual(path.read_bytes(),previous)
            self.assertEqual(list(Path(tmp).iterdir()),[path])
            alias=Path(tmp)/"linked"
            alias.symlink_to(path)
            before=path.read_bytes()
            self.assertEqual(run("verify", net,path,"-o",alias).returncode,2)
            self.assertEqual(path.read_bytes(),before)

    def test_bad_shape_and_exit_protocol(self):
        bad = [{},network([],[]),network(["x","x"],[]),network(["x"],[("x","x",["bad"])]),
               network(["x"],[("x","q",[])]),network(["x"],[("x","x",["eq"])])]
        bad[-1]["constraints"] *= 2
        for doc in bad:
            r = run("solve","-",stdin=json.dumps(doc))
            self.assertEqual(r.returncode,2)
            self.assertFalse(r.stdout)
            self.assertNotIn("Traceback",r.stderr)
        self.assertEqual(run("close","-",stdin='{"intervals":[],"intervals":[],"constraints":[]}').returncode,2)
        net = HERE/"examples"/"closed-trap.json"
        self.assertEqual(run("solve",net,"--budget","0").returncode,3)
        self.assertEqual(run("solve",net,"--budget","-1").returncode,2)
        self.assertEqual(run("solve",net).returncode,1)
        self.assertEqual(run("close",net).returncode,0)
        self.assertEqual(json.loads(run("compose","m","m").stdout)["allow"],["p"])
        self.assertEqual(run("verify","-","-").returncode,2)
        for model in (None, {"A":[0,0]}, {x:[False,1] for x in "ABCD"}):
            self.assertEqual(run("verify",net,"-",stdin=json.dumps({"model":model})).returncode,2)


if __name__ == "__main__":
    unittest.main()
