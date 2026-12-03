"""A set/relation interpreter and a full-subsequence oracle, independent of Stage."""
from itertools import combinations, product
from pathlib import Path
import json
import random
import unittest
from stage import load, Stage, ScriptError

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / "examples" / (name + ".json")).read_text())


class Oracle:
    def __init__(self, obj):
        self.obj = obj
        self.worlds = {w["id"]: w for w in obj["worlds"]}
        self.relations = {
            a: {(x, y) for x in self.worlds for y in self.worlds
                if self.worlds[x]["see"][a] == self.worlds[y]["see"][a]}
            for a in obj["agents"]}

    def at(self, f, live, w):
        if isinstance(f, str):
            return f in self.worlds[w]["true"]
        if f[0] == "K":
            return all(self.at(f[2], live, v) for u, v in self.relations[f[1]] if u == w and v in live)
        if f[0] == "not":
            return not self.at(f[1], live, w)
        vals = [self.at(c, live, w) for c in f[1:]]
        return all(vals) if f[0] == "and" else any(vals)

    def replay(self, chosen):
        live = set(self.worlds)
        for rnd in self.obj["rounds"]:
            forms = [l["says"] for l in rnd["lines"] if l["id"] in chosen]
            live = {w for w in live if all(self.at(f, live, w) for f in forms)}
            if self.obj["actual"] not in live:
                return None
        return live

    def min_cues(self):
        ids = [l["id"] for rnd in self.obj["rounds"] for l in rnd["lines"]]
        solutions = []
        for n in range(len(ids)+1):
            for c in combinations(ids, n):
                live = self.replay(c)
                if live and self.at(self.obj["goal"], live, self.obj["actual"]):
                    solutions.append((c,live))
        return solutions[0] if solutions else None


def sample(seed):
    rng = random.Random(seed)
    atoms = ["p", "q"]
    agents = ["a", "b"]
    def formula(depth=2):
        if depth == 0 or rng.random() < .25:
            return rng.choice(atoms)
        op = rng.choice(["K", "not", "and", "or"])
        if op == "K":
            return [op, rng.choice(agents), formula(depth-1)]
        return [op,formula(depth-1)] if op == "not" else [op,formula(depth-1),formula(depth-1)]
    worlds = [dict(id=str(i), true=[p for p in atoms if rng.randrange(2)],
                   see={a:str(rng.randrange(2)) for a in agents}) for i in range(4)]
    rounds = [dict(name=str(i), lines=[dict(id=f"{i}-{j}", text="cue", says=formula())
                                       for j in range(2)]) for i in range(4)]
    return dict(title="seed "+str(seed), facts=atoms, agents=agents, worlds=worlds, actual="0",
                rounds=rounds, goal=formula(3))


class Checks(unittest.TestCase):
    def test_muddy(self):
        s = load(HERE / "examples/night-watch.json")
        out = s.rehearse()
        self.assertEqual([len(out["initial"]["worlds"])]+[len(r["after"]["worlds"]) for r in out["rounds"]], [8,7,4,1])
        self.assertEqual(out["first_reveal"], 3)
        self.assertEqual(s.shortest(1)["status"], "budget")
        self.assertEqual(s.shortest(1000)["lines"],list(Oracle(read("night-watch")).min_cues()[0]))

    def test_dialog(self):
        self.assertEqual(Stage(read("curtain-together")).rehearse()["status"],"complete")
        apart = Stage(read("curtain-apart")).rehearse()
        self.assertEqual(apart["rounds"][-1]["rejected"],["reply"])
        self.assertEqual(apart["first_reveal"], 1)
        obj = read("curtain-together")
        obj["goal"] = ["and","亮",["not","亮"]]
        self.assertEqual(Stage(obj).shortest(100)["status"],"impossible")

    def test_two_world_exhaustion(self):
        # 4 S5 observation structures, 4 valuations, 2 choices of actual,
        # 25 cue pairs and both timings: 1600 rehearsals.
        forms = ["p", ["not","p"], ["K","a","p"], ["not",["K","b","p"]], ["K","b",["K","a","p"]]]
        for split_a,split_b,p0,p1,actual in product(range(2), repeat=5):
            worlds = [dict(id=str(i),true=["p"] if p else [],
                           see={"a":str(i*split_a),"b":str(i*split_b)}) for i,p in enumerate((p0,p1))]
            for f,g in product(forms,repeat=2):
                cues = [dict(id=str(i),text="cue",says=q) for i,q in enumerate([f,g])]
                for groups in ([cues], [[cues[0]],[cues[1]]]):
                    obj = dict(title="toy",facts=["p"],agents=["a","b"],worlds=worlds,actual=str(actual),
                               rounds=[dict(name="round",lines=group) for group in groups],goal=forms[-1])
                    oracle = Oracle(obj)
                    out = Stage(obj).rehearse()
                    ref = oracle.replay(["0","1"])
                    if ref is None:
                        self.assertEqual(out["status"],"dishonest")
                    else:
                        self.assertEqual(out["status"],"complete")
                        self.assertEqual(set(out["rounds"][-1]["after"]["worlds"]),ref)

    def verify_evidence(self, e, oracle, live):
        self.assertEqual(e["value"],oracle.at(e["formula"], live, e["at"]))
        if "accessible" in e:
            a = e["formula"][1]
            self.assertEqual(set(e["accessible"]), {w for w in live if (e["at"], w) in oracle.relations[a]})
            if not e["value"]:
                w = e["witness"]
                self.assertIn(w["at"],e["accessible"])
                self.assertFalse(w["value"])
                self.assertEqual(w["formula"],e["formula"][2])
        for child in e.get("reasons",[]):
            self.verify_evidence(child, oracle, live)
        for key in ("witness","reason"):
            if key in e:
                self.verify_evidence(e[key], oracle, live)

    def test_oracle(self):
        for seed in range(32):
            obj = sample(seed)
            oracle,stage = Oracle(obj),Stage(obj)
            out = stage.shortest(10000)
            ref = oracle.min_cues()
            if ref is None:
                self.assertEqual(out["status"],"impossible",seed)
            else:
                self.assertEqual(out["lines"],list(ref[0]),seed)
                self.assertEqual(set(out["worlds"]),ref[1],seed)
            trace = stage.rehearse()
            current = set(oracle.worlds)
            self.verify_evidence(trace["initial"]["goal"],oracle,current)
            for r in trace["rounds"]:
                for cue in r["lines"]:
                    if "evidence" in cue:
                        self.verify_evidence(cue["evidence"],oracle,current)
                if "after" in r:
                    current = set(r["after"]["worlds"])
                    self.verify_evidence(r["after"]["goal"],oracle,current)
                    for a,card in r["after"]["cards"].items():
                        self.assertEqual(set(card["possible"]),{w for w in current if ("0",w) in oracle.relations[a]})

    def test_input_errors(self):
        for key,value in [("actual", "missing"),("facts",["亮","亮"]),("agents", ["other"]),
                          ("goal",["K","不存在","亮"]),("goal",["or",{}]),("worlds",[])]:
            obj = read("curtain-apart")
            obj[key] = value
            with self.assertRaises(ScriptError):
                Stage(obj)
        with self.assertRaises(ScriptError):
            Stage(read("night-watch")).rehearse(["missing"])

if __name__ == "__main__":
    unittest.main()
