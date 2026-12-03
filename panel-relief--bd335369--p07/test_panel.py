"""Independent seat-permutation verifier and regression fixtures."""
import copy
from itertools import permutations
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from panel import InputError, solve

SAMPLES = Path(__file__).parent / "samples"
def load(name="cross-room"):
    return json.loads((SAMPLES / (name + ".json")).read_text())

def oracle(data):
    rooms = data["rooms"]
    judges = {j["id"]: j for j in data["judges"] if j["present"]}
    slots = [(r["id"], role) for r in rooms for role in ["chair", *["wing"]*len(r["wings"])]]
    listed = [j for r in rooms for j in [r["chair"], *r["wings"]]]
    old = dict(zip(listed, slots))
    scores = {}
    for trial in permutations(judges, len(slots)):
        now = dict(zip(trial, slots))
        repeats = 0
        for r in rooms:
            assigned = [j for j in trial if now[j][0] == r["id"]]
            if not judges[assigned[0]]["can_chair"]:
                break
            if any(set(judges[j].get("apart", [])) & set(assigned) for j in assigned):
                break
            if any(t["school"] in judges[j].get("schools", []) or t["id"] in judges[j].get("avoid", [])
                   for j in assigned for t in r["teams"]):
                break
            repeats += sum(judges[j].get("history", {}).get(t["id"], 0) for j in assigned for t in r["teams"])
        else:
            changes = sum(old.get(j) != now.get(j) for j in judges)
            switches = sum(old[j][1] != now[j][1] for j in now.keys() & old.keys())
            normalized = tuple(sorted(now.items()))
            scores[normalized] = changes, repeats, switches
    return scores


class PanelTest(unittest.TestCase):
    def verify(self, data):
        scores = oracle(data)
        out = solve(data)
        if not scores:
            self.assertEqual(out["status"], "infeasible")
            self.assertIsNone(out["panels"])
            self.assertTrue(out["diagnostics"])
            return out
        self.assertEqual(out["status"], "optimal")
        table = out["panels"]
        normalized = tuple(sorted((j, (r, role)) for r, p in table.items()
                                  for role, people in [("chair", [p["chair"]]), ("wing", p["wings"])]
                                  for j in people))
        self.assertEqual(scores[normalized], min(scores.values()))
        self.assertEqual(tuple(out["objective"].values()), scores[normalized])
        self.assertEqual(len(out["changes"]), out["objective"]["changed_present"])
        return out

    def test_cross_room(self):
        out = self.verify(load())
        self.assertEqual(tuple(out["objective"].values()), (2, 1, 0))
        self.assertIn("溪桥", str(out["direct_checks"][0]["reserves"]["苏越"]))

    def test_absence_overlay_and_group(self):
        data = load("wwdc-r1")
        out = solve(data, absent=["1-C"])
        data["judges"][0]["present"] = False
        self.assertEqual(self.verify(data), out)
        self.assertTrue(out["direct_checks"][0]["reserves"]["Reserve"])

    def test_wings_unordered(self):
        data = load()
        data["judges"][0]["present"] = True
        original = self.verify(data)
        data["rooms"][0]["wings"].reverse()
        self.assertEqual(original, self.verify(data))
        self.assertEqual(original["changes"], [])

    def test_no_chair(self):
        data = load()
        for j in data["judges"]:
            j["can_chair"] = False
        self.assertIn("主席候选 0 人", str(self.verify(data)["diagnostics"]))

    def test_global_shared_chair(self):
        data = load()
        data["judges"][-1]["can_chair"] = False
        out = self.verify(data)
        self.assertTrue(all(out["candidate_counts"].values()))
        self.assertIn("涉及已占席", str(out["diagnostics"]))

    def test_shortage(self):
        data = load()
        data["judges"][-1]["present"] = False
        self.verify(data)

    def test_pair_dead_end(self):
        data = load()
        data["judges"][1]["apart"] = ["陈弦"]
        self.assertIn("同组互斥", str(self.verify(data)["diagnostics"]))

    def test_determinism_and_priorities(self):
        data = load()
        data["judges"].append({"id":"丁", "present":True,"can_chair":True, "history":{"青禾":30}})
        out = self.verify(data)
        self.assertEqual(len(out["changes"]), 1)  # primary beats repeat cost
        data["judges"].append({**data["judges"][-1], "id":"丙"})
        expected = self.verify(data)
        data["judges"].reverse()
        data["rooms"].reverse()
        self.assertEqual(self.verify(data), expected)
        data["judges"][0]["history"] = {}
        self.assertEqual(self.verify(data)["objective"]["repeat_encounters"], 0)

    def test_budget(self):
        data = load("wwdc-r1")
        self.assertEqual(solve(data, budget=1)["status"], "unknown")
        self.assertEqual(solve(data, budget=2)["status"], "feasible")

    def test_limits(self):
        data = load()
        bads = [{"judges": [dict(id=str(i), present=True, can_chair=True) for i in range(17)]},
                {"rooms": data["rooms"] * 4}, {"rooms": [dict(data["rooms"][0], chair="无此人")]},
                {"judges": [dict(j, presents=True) for j in data["judges"]]}]
        for overrides in bads:
            with self.assertRaises(InputError):
                solve({**data, **overrides})

    def test_cli(self):
        cmd = [sys.executable, str(SAMPLES.parent / "panel.py"), "-"]
        run = subprocess.run(cmd+["--json"], input=json.dumps(load()), text=True, capture_output=True)
        self.assertEqual(json.loads(run.stdout)["status"], "optimal")
        run = subprocess.run(cmd, input='{"round":"a","round":"b"}', text=True,capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertIn("重复字段", run.stderr)

    def test_random_permutations(self):
        rng = random.Random(714)
        for _ in range(80):
            data = copy.deepcopy(load())
            for j in data["judges"]:
                j["present"] = rng.random() < .87
                j["can_chair"] = rng.random() < .65
                j["apart"] = [other["id"] for other in data["judges"] if other != j and rng.random() < .08]
                j["history"] = {"白塔": rng.randrange(3)}
                j["avoid"] = ["平川"] if rng.random() < .12 else []
            self.verify(data)

if __name__ == "__main__":
    unittest.main(verbosity=2)
