import copy
import itertools
import unittest

import boundary
import series

from test_series import case, jet


class SharpPrecision(unittest.TestCase):
    def test_replay_all_operations_and_zero_jets(self):
        samples = [case(jet([0, "-3/2", 1], 4), n=2),
                   case(jet(["2/3", -1], 3), "reciprocal", n=1)]
        for op in ("add", "subtract", "multiply", "compose"):
            for p, q in itertools.product((1, 2, 3), repeat=2):
                for f in ([], [1], [0, -1][:p]):
                    for g in ([], [0, 1][:q]):
                        samples.append(case(jet(f, p), op, jet(g, q)))
        for spec in samples:
            with self.subTest(spec=spec):
                witness = boundary.make(spec)
                boundary.verify(spec, witness)
                a, b = witness["extensions"]
                self.assertNotEqual(a["next_coefficient"], b["next_coefficient"])
                self.assertEqual(len(witness["common_prefix"]), witness["first_unknown_degree"])
                self.assertEqual(series.solve(a["case"])["coefficients"],
                                 witness["common_prefix"] + [a["next_coefficient"]])
                self.assertEqual(series.solve(b["case"])["coefficients"],
                                 witness["common_prefix"] + [b["next_coefficient"]])

    def test_both_unknown_tails_needed(self):
        for op, expected in (("multiply", 5), ("compose", 6)):
            spec = case(jet([], 2), op, jet([], 3))
            proof = boundary.make(spec)
            self.assertEqual(proof["first_unknown_degree"], expected)
            self.assertEqual([x["next_coefficient"] for x in proof["extensions"]], ["0", "1"])
            b = proof["extensions"][1]["case"]
            self.assertEqual(b["f"]["coefficients"][-1], "1")
            self.assertEqual(b["g"]["coefficients"][-1], "1")

    def test_tampering(self):
        spec = case(jet([1, 0, "1/2"], 4), "compose", jet([0, 0, 1], 5))
        orig = boundary.make(spec)
        changes = [
            (("first_unknown_degree",), 6), (("common_prefix", 4), "1/9"),
            (("extensions", 0, "next_coefficient"), "-2"),
            (("extensions", 0, "case", "f", "coefficients", 0), "17"),
            (("extensions", 0, "case", "g", "precision"), 7),
            (("extensions", 0, "case", "precision"), 7),
            (("extensions", 0, "case", "operation"), "multiply"),
            (("extensions", 1), copy.deepcopy(orig["extensions"][0])),
        ]
        for path, change in changes:
            with self.subTest(path=path):
                proof = copy.deepcopy(orig)
                section = proof
                for key in path[:-1]:
                    section = section[key]
                section[path[-1]] = change
                with self.assertRaises(series.Invalid):
                    boundary.verify(spec, proof)
