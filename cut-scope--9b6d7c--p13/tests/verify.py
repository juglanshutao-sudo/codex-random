import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from horn import program, query
from solver import walk

def run(source, goal, limit=2000):
    goals, variables = query(goal)
    return list(walk(program(source), goals, variables, limit))

def fixture(name):
    return (ROOT / "examples" / (name + ".pl")).read_text()

def answers(events):
    return [e["binding"] for e in events if e["kind"] == "answer"]

class Semantics(unittest.TestCase):
    def test_moving_cut(self):
        for file, wanted in [("after", ["red","gold"]), ("before", ["red","blue","gold"]),
                             ("none", ["red","blue","other","gold"]), ("failure", ["gold"])]:
            with self.subTest(file=file):
                events = run(fixture(file), "pick(X)")
                self.assertEqual(answers(events), [{"X": x} for x in wanted])
                self.assertEqual(events[-1]["status"], "exhausted")

    def test_concrete_owners(self):
        cut, = [e for e in run(fixture("after"), "pick(X)") if e["kind"] == "cut"]
        self.assertEqual(cut["owner"], 2)
        self.assertEqual([s.split()[0] for s in cut["removed"]], ["C3/K2","C2/K4"])
        self.assertEqual([s.split()[0] for s in cut["kept"]], ["C1/K6"])

    def test_top_level_cut(self):
        events = run(fixture("none"), "?- pick(X), !.")
        self.assertEqual(answers(events), [{"X":"red"}])
        cut, = [e for e in events if e["kind"] == "cut"]
        self.assertEqual(cut["owner"], 0)
        self.assertFalse(cut["kept"])

    def test_recursive_refresh(self):
        self.assertEqual([a["Target"] for a in answers(run(fixture("recursive"), "path(a,Target)"))],
                         ["b","c","e","d"])

    def test_redo_enters_alternative_with_original_boundary(self):
        events = run("p(X) :- q(X). p(X) :- q(X), !. p(c). q(a). q(b).", "p(X)")
        self.assertEqual([a["X"] for a in answers(events)], ["a","b","a"])
        cut, = [e for e in events if e["kind"] == "cut"]
        self.assertEqual([s.split()[0] for s in cut["removed"]], ["C3/K5","C1/K3"])

    def test_unbound_equivalence_and_anonymous(self):
        self.assertEqual(answers(run("same(X,X).", "same(A,B)")),
                         [{"A":"_G1","B":"_G1"}])
        self.assertEqual(answers(run("p(_,_).", "p(A,B)")), [{"A":"_G1","B":"_G2"}])
        self.assertEqual(answers(run("same(X,X).", "same(a,b)")), [])

    def test_duplicate_proofs(self):
        self.assertEqual(answers(run("p(a). p(a).", "p(_)")), [{},{}])

    def test_failure_and_zero_cost_completion(self):
        self.assertEqual(run("p(a).", "p(b)", 1)[-1]["status"], "exhausted")
        self.assertEqual(run("p(a).", "p(a)", 2)[-1]["status"], "exhausted")

    def test_limit_and_left_recursion(self):
        events = run("p(X) :- p(X). p(ok).", "p(X)", 1100)
        self.assertEqual(answers(events), [])
        self.assertEqual(events[-1], dict(kind="end", status="truncated", steps=1100, answers=0))
        events = run(fixture("truncated"), "p(X)", 8)
        self.assertEqual([a["X"] for a in answers(events)], ["red"]*3)
        self.assertEqual(events[-1]["status"], "truncated")

    def test_invalid_inputs(self):
        for source, goal in [("p(f(a)b).","p(X)"),("p(a)","p(X)"),("p(a).","p(X). extra"),
                             ("p(a).","p(X,Y)"),("p :- bad.","p"),("p(a).","X"),
                             ("p(2).","p(X)"),("p(a); q.","p")]:
            with self.subTest(source=source, goal=goal), self.assertRaises(ValueError):
                run(source, goal)

class Cli(unittest.TestCase):
    def cli(self, *args, keys=None):
        return subprocess.run([sys.executable, str(ROOT / "cut_scope.py"), *args],
                              cwd=ROOT, input=keys, capture_output=True, text=True)

    def test_interactive_next(self):
        proc = self.cli("examples/none.pl", "pick(X)", "--next", keys="\nq\n")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("X=blue", proc.stdout)
        self.assertIn("stopped", proc.stdout)
        self.assertNotIn("X=other", proc.stdout)

    def test_json_and_exit_codes(self):
        proc = self.cli("examples/truncated.pl","p(X)","--json","--limit","3")
        self.assertEqual(proc.returncode, 3)
        self.assertEqual(json.loads(proc.stdout)[-1]["status"], "truncated")
        bad = self.cli("examples/none.pl", "pick(f(X),)")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("查询:1:", bad.stderr)

if __name__ == "__main__":
    unittest.main(verbosity=2)
