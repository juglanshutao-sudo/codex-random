import copy
import json
import math
import subprocess
import sys
import unittest
from itertools import combinations, permutations
from pathlib import Path

import orders


def oracle_shape(values):
    return tuple(1 + sum(a < b for a in values) for b in values)


def oracle_occurrences(word, k):
    return {ix: oracle_shape([word[i] for i in ix])
            for ix in combinations(range(len(word)), k)}


def all_words(n):
    return permutations(range(1, n + 1))


class EnumerationTests(unittest.TestCase):
    def compare_sets(self, bases, top):
        for n in range(top + 1):
            words = list(all_words(n))
            sizes = {len(p) for basis in bases for p in basis}
            seen = {w: {shape for k in sizes for shape in oracle_occurrences(w, k).values()} for w in words}
            for basis in bases:
                report = orders.enumerate_class(n, basis, None)
                allowed = {w for w in words if seen[w].isdisjoint(basis)}
                actual = [tuple(w) for w in report["permutations"]]
                self.assertEqual(set(actual), allowed, (n, basis))
                self.assertEqual(len(actual), len(allowed))
                self.assertEqual(report["omitted"], 0)
                self.assertEqual(report["levels"][-1]["accepted"], len(allowed))
                for previous, current in zip(report["levels"], report["levels"][1:]):
                    self.assertEqual(current["attempted"], current["n"] * previous["accepted"])
                    self.assertEqual(current["accepted"] + current["rejected"], current["attempted"])
                if report["first_pruned_in_traversal"]:
                    cut = report["first_pruned_in_traversal"]
                    self.assertTrue(orders.verify(cut["certificate"]))
                    child = cut["certificate"]["permutation"]
                    self.assertEqual(child[cut["insert_after"]], max(child))
                    self.assertEqual([v for v in child if v != max(child)], cut["parent"])

    def test_all_64_ternary_bases_through_six(self):
        trio = list(all_words(3))
        self.compare_sets([basis for k in range(7) for basis in combinations(trio, k)], 6)

    def test_all_length_four_singletons_and_mixed_bases(self):
        self.compare_sets([(p,) for p in all_words(4)] + [
            ((2, 1), (1, 3, 2)), ((2, 4, 1, 3), (3, 1, 4, 2)),
            ((1,),), ((1, 2), (2, 1)), ((1, 2, 3), (1, 2, 3, 4))], 6)

    def test_known_sequences_and_order_limits(self):
        for basis, seq in [
            ([], [math.factorial(n) for n in range(10)]),
            ([(1, 2, 3)], [math.comb(2*n, n)//(n+1) for n in range(10)]),
            ([(1, 2, 3), (3, 2, 1)], [1, 1, 2, 4, 4, 0, 0, 0, 0, 0]),
            ([(1,)], [1] + [0]*9),
            ([(1, 2)], [1]*10),
        ]:
            report = orders.enumerate_class(9, basis, 0)
            self.assertEqual([row["accepted"] for row in report["levels"]], seq)
            self.assertEqual(report["omitted"], seq[-1])
        self.assertEqual(orders.enumerate_class(0, [], 1)["permutations"], [[]])
        self.assertEqual(orders.enumerate_class(3, [(1, 2, 3, 4)])["omitted"], 0)

    def test_sage_fourth_order_reference_list(self):
        expected = {"4123", "4213", "4231", "4312", "4321", "3412", "3421",
                    "2341", "3241", "1234", "2134", "2314", "3124", "3214"}
        actual = orders.enumerate_class(4, [(1, 3, 2)], None)["permutations"]
        self.assertEqual({"".join(map(str, w)) for w in actual}, expected)


class WitnessTests(unittest.TestCase):
    def test_first_completion_with_ties_and_gap_positions(self):
        for n in range(7):
            for word in all_words(n):
                basis = [(2, 3, 1), (1, 2), (2, 1, 3), (4, 3, 2, 1)]
                found = [(ix[-1], j, ix) for j, p in enumerate(basis)
                         for ix, shape in oracle_occurrences(word, len(p)).items() if shape == p]
                doc = orders.inspect_word(word, basis)
                self.assertEqual(doc["avoids"], not found)
                if found:
                    _, j, ix = min(found)
                    self.assertEqual(doc["witness"]["positions"], [i + 1 for i in ix])
                    self.assertEqual(doc["witness"]["pattern"], list(basis[j]))
                    self.assertTrue(orders.verify(doc))

    def test_external_fixture_and_gapped_witness(self):
        doc = orders.inspect_word([1, 3, 2, 4], [[2, 1]])
        self.assertEqual(doc["witness"]["positions"], [2, 3])
        doc = orders.inspect_word([3, 1, 4, 2], [[2, 3, 1]])
        self.assertEqual(doc["witness"]["positions"], [1, 3, 4])
        self.assertEqual(doc["witness"]["values"], [3, 4, 2])
        self.assertEqual(orders.inspect_word(range_list := list(range(1, 13)), [range_list])["witness"]["positions"], range_list)

    def test_certificate_tampering(self):
        doc = orders.inspect_word((3, 1, 4, 2), [(2, 3, 1)])
        for key, value in [("positions", [0, 3, 4]), ("positions", [1, 3, 5]),
                           ("positions", [True, 3, 4]), ("positions", [1, 3, 3]),
                           ("positions", [1, 3]), ("values", [3, 4, 1]),
                           ("values", [3., 4, 2]), ("pattern", [1, 3, 2])]:
            modified = copy.deepcopy(doc)
            modified["witness"][key] = value
            with self.assertRaises(ValueError):
                orders.verify(modified)
        doc["permutation"] = [3, 2, 4, 1]
        doc["witness"]["positions"] = [1, 2, 4]
        doc["witness"]["values"] = [3, 2, 1]
        with self.assertRaises(ValueError):
            orders.verify(doc)
        self.assertTrue(orders.verify(orders.inspect_word((), [(1,)])))

    def test_independent_avoidance_check_and_forgery(self):
        for word in all_words(5):
            for p in all_words(3):
                doc = orders.inspect_word(word, [p])
                self.assertTrue(orders.verify(doc))
                if not doc["avoids"]:
                    forged = {**doc, "avoids": True, "witness": None}
                    with self.assertRaisesRegex(ValueError, "避免性断言不成立"):
                        orders.verify(forged)
        for modifications in [{"witness": {}}, {"avoids": 1}]:
            doc = {**orders.inspect_word((), []), **modifications}
            with self.assertRaises(ValueError):
                orders.verify(doc)
        doc = orders.inspect_word((), [])
        del doc["witness"]
        with self.assertRaises(ValueError):
            orders.verify(doc)

    def test_invalid_inputs(self):
        for word in ([1, 1], [0, 2], [2], [True], [1.0], list(range(1, 14))):
            with self.assertRaises(ValueError):
                orders.inspect_word(word, [])
        for n, basis, limit in [(-1, [], 1), (10, [], 0), (2, [[]], 0),
                                (2, [], -2), (True, [], 0), (1, [[2]], 0)]:
            with self.assertRaises(ValueError):
                orders.enumerate_class(n, basis, limit)
        self.assertEqual(orders.inspect_word([], [[1], [1]])["basis"], [[1]])


class CliTests(unittest.TestCase):
    def call(self, *args, stdin=None):
        return subprocess.run([sys.executable, str(Path(__file__).with_name("orders.py")), *args],
                              input=stdin, text=True, capture_output=True)

    def test_normal_entries(self):
        good = self.call("inspect", "[3,1,4,2]", "--avoid", "2,3,1")
        self.assertEqual(good.returncode, 0)
        verified = self.call("verify", "-", stdin=good.stdout)
        self.assertEqual(json.loads(verified.stdout), {"verified": True})
        avoiding = self.call("inspect", "1,2,3", "--avoid", "3,1,2")
        self.assertEqual(self.call("verify", "-", stdin=avoiding.stdout).returncode, 0)
        run = self.call("enumerate", "4", "--avoid", "1,3,2", "--limit", "all")
        self.assertEqual(len(json.loads(run.stdout)["permutations"]), 14)
        self.assertTrue(json.loads(self.call("demo").stdout)["verified"])

    def test_reject_bad_cli(self):
        for command in [("inspect", "2,2"), ("enumerate", "10"), ("verify", "-"),
                        ("enumerate", "2", "--limit", "-1"), ("inspect", "[]", "--avoid", "[]")]:
            result = self.call(*command, stdin="{}")
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
            self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
