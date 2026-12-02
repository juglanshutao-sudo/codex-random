"""Independent adjacency-matrix walk oracle plus certificate and CLI regressions."""
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import jug

ROOT = Path(__file__).resolve().parent


def model(caps, start, operations, goal):
    return jug.parse({"jugs": [{"name": chr(65+i), "capacity": c, "start": s}
                               for i, (c, s) in enumerate(zip(caps, start))],
                      "operations": list(operations), "goal": goal})


def edge(before, after, caps, ops):
    changes = [i for i in range(len(caps)) if before[i] != after[i]]
    if len(changes) == 1:
        i, = changes
        return (("fill" in ops and after[i] == caps[i]) or
                ("empty" in ops and after[i] == 0))
    if len(changes) != 2 or "pour" not in ops or sum(before) != sum(after):
        return False
    donor = next(i for i in changes if after[i] < before[i])
    receiver = next(i for i in changes if after[i] > before[i])
    return after[donor] == 0 or after[receiver] == caps[receiver]


def walk_oracle(start, states, adjacency):
    # Count every walk of exactly d steps, including cyclic walks. The first
    # positive coefficient for each state is the shortest distance and count.
    current = {start: 1}
    answer = {}
    for depth in range(len(states)):
        following = {}
        for state, count in current.items():
            answer.setdefault(state, (depth, count))
            for after in adjacency[state]:
                following[after] = following.get(after, 0) + count
        current = following
    return answer


class JugTest(unittest.TestCase):
    def test_all_small_graphs(self):
        checks = 0
        for caps in ((1, 2), (2, 2), (1, 1, 1)):
            states = list(itertools.product(*(range(c+1) for c in caps)))
            for mask in range(8):
                operations = [op for i, op in enumerate(("fill", "empty", "pour")) if mask >> i & 1]
                adjacency = {s: [t for t in states if edge(s,t,caps,operations)] for s in states}
                for start in states:
                    expected = walk_oracle(start, states, adjacency)
                    for target in states:
                        goal = {"volumes": {chr(65+i): a for i,a in enumerate(target)}}
                        p = model(caps, start, operations, goal)
                        cert = jug.solve(p, len(states))
                        if target in expected:
                            pair = cert["distance"], int(cert["shortest_routes"])
                            self.assertEqual(pair, expected[target])
                        else:
                            self.assertEqual(cert["status"], "unreachable")
                        self.assertEqual(jug.verify(p, cert, len(states))["verified"], cert["status"])
                        checks += 1
        self.assertEqual(checks, 1448)

    def test_multi_goal_first_layer_counts(self):
        for goal, expected in (({"any": 1}, (1, "3")), ({"any": 0}, (0, "1")),
                               ({"volumes":{"A":1,"C":1}}, (2, "2"))):
            p = model([1,1,1], [0,0,0], ["fill"], goal)
            result = jug.solve(p, 8)
            self.assertEqual((result["distance"], result["shortest_routes"]), expected)

    def test_forgeries_and_replay(self):
        p = jug.parse(jug.read_json(ROOT / "examples/uva571.json"))
        cert = jug.solve(p, 100)
        with self.assertRaisesRegex(jug.Invalid, "route count"):
            jug.verify(p, dict(cert, shortest_routes="2"), 100)
        cert["route"][1]["after"] = [2,3]
        with self.assertRaisesRegex(jug.Invalid, "step 2"):
            jug.verify(p, cert, 100)
        with self.assertRaisesRegex(jug.Invalid, "no water"):
            jug.checked_steps(p, [["empty","B"]])
        with self.assertRaisesRegex(jug.Invalid, "same jug"):
            jug.checked_steps(p, [["pour","A","A"]])
        with self.assertRaisesRegex(jug.Invalid, "unavailable"):
            jug.checked_steps(model([1,1], [1,0], ["pour"], {"any":1}), [["fill","B"]])

    def test_check_unreachable(self):
        p = jug.parse(jug.read_json(ROOT / "examples/unreachable.json"))
        proof = jug.solve(p, 10)
        proof["closed_set"].pop()
        with self.assertRaisesRegex(jug.Invalid, "escapes"):
            jug.verify(p, proof, 10)
        q = model([3,5], [1,0], ["pour"], {"any":3})
        with self.assertRaisesRegex(jug.Invalid, "digest"):
            jug.verify(q, proof, 10)

    def test_end_to_end(self):
        def run(*args, code=0, stdin=None):
            r = subprocess.run([sys.executable, str(ROOT / "jug.py"), *args],
                               input=stdin, text=True, capture_output=True)
            self.assertEqual(r.returncode, code, r.stderr)
            return r
        example = ROOT / "examples/uva571.json"
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "proof.json"
            f.write_text(run("solve",example).stdout)
            limited = json.loads(run("verify",example,f,"--budget","1",code=3).stdout)
            self.assertEqual(limited["phase"], "audit_optimality")
            closed = ROOT / "evidence/closed-proof.json"
            impossible = ROOT / "examples/unreachable.json"
            limited = json.loads(run("verify",impossible,closed,"--budget","1",code=3).stdout)
            self.assertEqual(limited["phase"], "audit_closed_set")
            damaged = jug.read_json(closed)
            damaged["closed_set"][0][0] = True
            self.assertIn("invalid closed-set",run("verify",impossible,"-","--budget","1",code=2,
                                                  stdin=json.dumps(damaged)).stderr)
            check = json.loads(run("verify",example,f).stdout)
            self.assertEqual(check["distance"],6)
            self.assertTrue(json.loads(run("replay",example,f).stdout)["goal_reached"])
            insufficient = run("solve",example,"--budget","2",code=3)
            self.assertEqual(json.loads(insufficient.stdout)["status"], "budget_exhausted")
            f.write_text(insufficient.stdout)
            self.assertIn("certify",run("verify",example,f,code=2).stderr)
            self.assertIn("duplicate",run("solve","-",code=2,stdin='{"a":1,"a":2}').stderr)
            partial = run("replay",example,"-",stdin='[["fill","A"]]')
            self.assertFalse(json.loads(partial.stdout)["goal_reached"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
