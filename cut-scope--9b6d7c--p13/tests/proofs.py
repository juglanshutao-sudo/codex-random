"""Audit same-value proofs, the two cut owners and branch history rollback."""
import unittest
from verify import ROOT
from horn import program, query
from solver import walk

def inspect(source):
    db = program((ROOT / "examples/proofs.pl").read_text())
    goals, variables = query(source)
    return list(walk(db, goals, variables, proofs=True))

class ProofTests(unittest.TestCase):
    def test_duplicate_proofs_retain_distinct_choices(self):
        events = inspect("out(X,Y)")
        answers = [e for e in events if e["kind"] == "answer"]
        self.assertEqual([tuple(a["binding"].values()) for a in answers],
                         [("a","a"), ("a","b"), ("a","b"), ("c","c")])
        self.assertEqual([a["same_binding_as"] for a in answers], [None,None,2,None])
        self.assertEqual([a["proof"][-1].split()[0] for a in answers],
                         ["C4/K1","C4/K2","C4/K3","C1/K7"])
        self.assertEqual(len(answers[-1]["proof"]), 1)
        self.assertEqual(answers[1]["proof"][:-1], answers[2]["proof"][:-1])

    def test_cut_alternatives_by_source(self):
        cuts = [e for e in inspect("out(X,Y), !") if e["kind"] == "cut"]
        self.assertEqual([e["owner"] for e in cuts], [2,0])
        self.assertEqual([[s.split()[0] for s in e["removed"]] for e in cuts],
                         [["C3/K2","C3/K3","C2/K5"],["C4/K2","C4/K3","C1/K7"]])

if __name__ == "__main__":
    unittest.main(verbosity=2)
