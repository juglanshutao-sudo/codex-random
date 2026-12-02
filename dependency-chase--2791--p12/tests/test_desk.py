import copy
import importlib.util
import unittest


def schema(attrs="ABC", fds=(), parts=("AB", "BC"), queries=("A",)):
    return dict(attributes=list(attrs),
                fds=[dict(lhs=list(lhs), rhs=list(rhs)) for lhs, rhs in fds],
                parts=[list(p) for p in parts], queries=[list(q) for q in queries])


class Analysis(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("desk"), "Missing analysis API")
        from desk import analyze, replay
        self.analyze = analyze
        self.replay = replay

    def test_key_minimality_and_query_order(self):
        r = self.analyze(schema("ABCD", [("A", "B"), ("B", "A"), ("B", "C")], ["ABCD"]))
        self.assertEqual(r["keys"], [["A", "D"], ["B", "D"]])
        self.assertEqual(r["closures"][0]["result"], list("ABC"))
        self.assertEqual([s["added"] for s in r["closures"][0]["steps"]], [["B"], ["C"]])

    def test_empty_key_and_empty_determinant(self):
        spec = schema("AB", [("", "A"), ("A", "B")], ["A", "B"], [""])
        r = self.analyze(spec)
        self.assertEqual(r["keys"], [[]])
        self.assertTrue(r["chase"]["lossless"])
        self.assertTrue(r["preservation"]["preserved"])
        self.replay(spec, r)

    def test_book_three_part_example(self):
        s = schema("ABCD", [("A", "B"), ("B", "C"), ("CD", "A")], ["AD", "AC", "BCD"])
        r = self.analyze(s)
        self.assertTrue(r["chase"]["lossless"])
        self.assertFalse(r["preservation"]["preserved"])
        self.assertGreaterEqual(len(r["chase"]["steps"]), 3)
        self.replay(s, r)

    def test_indirect_projection_chain(self):
        # C→A is available on AC only through B, outside AC.
        s = schema("ABC", [("A","B"),("B","C"),("C","A")], ["AB","AC"])
        r = self.analyze(s)
        self.assertTrue(r["preservation"]["preserved"])
        target = r["preservation"]["checks"][1]
        self.assertTrue(any(len(step["derivation"]) >= 2 for step in target["steps"]))

    def test_independent_verdicts(self):
        cases = [
            ([("B","C")], ["AB","BC"], True, True),
            ([("A","B"), ("B","C")], ["AB","AC"], True, False),
            ([("A","B")], ["AB","BC"], False, True),
            ([("A","C")], ["AB","BC"], False, False),
        ]
        for fds, parts, lossless, preserved in cases:
            with self.subTest(fds=fds, parts=parts):
                s = schema(fds=fds, parts=parts)
                r = self.analyze(s)
                self.assertEqual(r["chase"]["lossless"], lossless)
                self.assertEqual(r["preservation"]["preserved"], preserved)
                if not lossless:
                    w = r["chase"]["counterexample"]
                    self.assertNotIn(w["extra"], w["rows"])
                    for part in s["parts"]:
                        cols = [s["attributes"].index(x) for x in part]
                        self.assertTrue(any(all(row[i] == w["extra"][i] for i in cols)
                                            for row in w["rows"]))
                if not preserved:
                    fail = next(c for c in r["preservation"]["checks"] if not c["ok"])
                    self.assertEqual(len(fail["witness"]), 2)
                self.replay(s, r)

    def test_tampered_or_incomplete_chase_rejected(self):
        s = schema(fds=[("B","C")])
        original = self.analyze(s)
        for mutation in ("rows", "drop", "final", "claim", "key"):
            r = copy.deepcopy(original)
            chase = r["chase"]
            if mutation == "rows":
                chase["steps"][0]["rows"] = [1, 1]
            elif mutation == "drop":
                chase["steps"].clear()
            elif mutation == "final":
                chase["final"][0][0] = 222
            elif mutation == "claim":
                chase["lossless"] = False
            else:
                r["keys"] = []
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.replay(s, r)

    def test_validation(self):
        for s in (schema("AAB", parts=["AB"]), schema(fds=[("Z","A")]),
                  schema(parts=["AB"]), schema(fds=[("A","")]),
                  schema(queries=["AA"]), dict(attributes="ABC"), schema(parts=["AB","AB","BC"])):
            with self.subTest(spec=s), self.assertRaises(ValueError):
                self.analyze(s)
