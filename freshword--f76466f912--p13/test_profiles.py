import copy
import random
import unittest

from check import verify
from freshword import profile
from model import FormatError, Machine, pair
from test_freshword import fixed_oracle


class BudgetTests(unittest.TestCase):
    def test_fewest_and_fastest_differ(self):
        a, b = pair("examples/tradeoff-left.json", "examples/tradeoff-right.json")
        proof = profile(a, b)
        self.assertEqual(verify(a, b, proof)["optimum"],
                         {"fewest_names": 1, "steps_at_fewest": 4,
                          "shortest_steps": 3, "names_for_shortest": 3})
        for budget, case in enumerate(proof["cases"], 1):
            self.assertEqual(len(case["word"]), fixed_oracle(a, b, range(budget)))
        proof["optimum"]["fewest_names"] = True
        with self.assertRaises(FormatError):
            verify(a, b, proof)

    def test_closure_deletion_and_budget_mismatch(self):
        a, b = pair("examples/left.json", "examples/right.json")
        proof = profile(a, b)
        self.assertEqual([c["result"] for c in proof["cases"]],
                         ["equivalent", "equivalent", "different"])
        for budget in (1, 2):
            case = copy.deepcopy(proof["cases"][budget-1])
            case["relation"].pop()
            with self.assertRaises(FormatError):
                verify(a, b, case)
        case = dict(proof["cases"][2], budget=2)
        with self.assertRaisesRegex(FormatError,"budget"):
            verify(a, b, case)
        proof["cases"][1] = proof["cases"][0]
        with self.assertRaises(FormatError):
            verify(a, b, proof)

    def test_zero_names_and_all_equal(self):
        a = Machine.read("examples/left.json")
        b = copy.deepcopy(a)
        self.assertIsNone(verify(a,b,profile(a,b))["optimum"])
        b.accept |= {b.start}
        self.assertEqual(set(verify(a,b,profile(a,b))["optimum"].values()), {0})

    def test_fixed_domain_differential(self):
        rng = random.Random(7641303)
        def make():
            states = {}
            for q in ("q", "s", "t"):
                states[q] = {
                    tag: {g: [rng.choice(("q","s","t")), rng.choice(("clear","store","keep"))]
                          for g in ("same","other")} for tag in ("scan","wait")
                }
            return Machine(("scan","wait"), "q", frozenset(s for s in states if rng.randrange(2)), states)
        for i in range(180):
            a = make()
            b = copy.deepcopy(a) if i % 4 == 0 else make()
            proof = profile(a,b)
            verify(a,b,proof)
            for k,case in enumerate(proof["cases"],1):
                got = len(case["word"]) if "word" in case else None
                self.assertEqual(got,fixed_oracle(a,b,range(k)))
