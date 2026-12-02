"""Boundary and certificate regressions; run with python3 -m unittest -v."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from eclipse import Invalid, check, count, ledger, majority, proof, read_json, strongest

ROOT = Path(__file__).resolve().parent


class Boundaries(unittest.TestCase):
    def test_incomparable_listed_vertex(self):
        profile = read_json(ROOT / "examples/isolate.json")
        self.assertEqual(count(profile)[1], [[0,1,0,1],[0,0,0,1],[0,0,0,1],[0,0,0,0]])
        for pair, basis in [(("A","B"), "stated-pair"), (("A","C"), "incomparable"),
                            (("C","D"), "listed-over-unranked")]:
            self.assertEqual(ledger(profile, *pair)["ballots"][0]["basis"], basis)
        profile["unranked"] = "abstain"
        self.assertEqual(count(profile)[1], [[0,1,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0]])
        for invalid in (["A"], ["A","B","B"], ["A","B","X"]):
            profile["ballots"][0]["listed"] = invalid
            with self.assertRaises(Invalid):
                count(profile)

    def test_invalid_ballots(self):
        for ballot in [
            {"weight": True, "ranks": []}, {"weight": -1, "ranks": []}, {"weight": 0.5, "ranks": []},
            {"weight": 2, "ranks": [["A","A"]]}, {"weight": 1, "ranks": [["A"],[]]},
            {"weight": 2, "pairs": [["A","B"],["B","A"]]}, {"weight": 2, "pairs": [["A","A"]]},
            {"weight": 2, "ranks": [["X"]]}, {"weight": 2, "ranks": [], "pairs": []}
        ]:
            with self.subTest(ballot=ballot), self.assertRaises(Invalid):
                count({"candidates":["A","B"], "unranked":"last", "ballots":[ballot]})

    def test_source_rows_and_transfer(self):
        profile = read_json(ROOT / "examples/workshop.json")
        note = ledger(profile, "Museum", "Workshop")
        self.assertEqual(note["totals"], {"forward":5,"reverse":8,"none":7})
        self.assertEqual(note["ballots"][1]["basis"], "transitive-pair")
        self.assertEqual(ledger(profile, "Museum", "Garden")["ballots"][0]["basis"], "tied-rank")
        self.assertEqual(ledger(profile, "Museum", "Garden")["ballots"][1]["basis"], "incomparable")

    def test_mutations_and_zero(self):
        profile = read_json(ROOT / "examples/classic45.json")
        edges = majority(count(profile)[1])
        cert = read_json(ROOT / "evidence/A-B.json")
        check(profile, edges, cert)
        for key, dirty in (("edge_strengths", [30,15,29]), ("source_side", ["A"]),
                           ("path", ["A","B"]), ("strength", 29)):
            broken = deepcopy(cert)
            broken["forward"][key] = dirty
            with self.subTest(key=key), self.assertRaises(Invalid):
                check(profile, edges, broken)
        profile["ballots"][0]["weight"] += 1
        with self.assertRaises(Invalid):
            check(profile, majority(count(profile)[1]), cert)
        profile = {"candidates":["A","B"], "unranked":"last", "ballots":[]}
        edges = majority(count(profile)[1])
        zero = proof(profile, edges, strongest(edges), "A", "B")
        self.assertEqual(zero["result"], "tie")
        self.assertEqual(zero["forward"]["path"], [])
        check(profile, edges, zero)

    def test_duplicate_json_fields(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "ambiguous.json"
            path.write_text('{"ballots":[{"weight":1,"weight":2}]}')
            with self.assertRaisesRegex(Invalid, "duplicate JSON key"):
                read_json(path)


if __name__ == "__main__":
    unittest.main()
