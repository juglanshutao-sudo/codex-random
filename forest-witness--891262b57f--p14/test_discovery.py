import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from discover import discover
from test_witness import BASE, check_tree, exhaustive, load, n
from witness import InputError, ResourceLimit, parse


class DiagnosisTest(unittest.TestCase):
    def verify_diagnosis(self, doc, tokens, result):
        issue = result["divergence"]
        for i, rows in enumerate(result["witnesses"]):
            check_tree(self, doc, tokens, rows)
            index = 0
            for step in issue["tree_path"]:
                index = rows[index]["children"][step]
            self.assertEqual(index, issue["witness_rows"][i])
            actual = rows[index]
            alternative = issue["alternatives"][i]
            self.assertEqual(actual["symbol"], issue["symbol"])
            self.assertEqual(actual["span"], issue["span"])
            self.assertEqual(actual["rule"], alternative["rule"])
            self.assertEqual(alternative["source"], doc["rules"][actual["rule"]])
            self.assertEqual(alternative["child_spans"], [rows[c]["span"] for c in actual["children"]])
        first, second = issue["alternatives"]
        self.assertNotEqual(first, second)
        self.assertEqual(issue["reason"], "span_split" if first["rule"] == second["rule"] else "rule_choice")
        start, end = issue["span"]
        self.assertEqual(issue["tokens"], tokens[start:end])
        local_doc = dict(doc, start=issue["symbol"])
        self.assertEqual(issue["local_parse_count"], exhaustive(local_doc, tokens[start:end]))
        self.assertGreaterEqual(issue["local_parse_count"], 2)

    def test_rule_choice_and_hidden_split(self):
        for doc, tokens, reason in [(load("expression"), ["id", "+", "id", "*", "id"], "rule_choice"),
                                     (load("wrapped"), ["f", "(", "x", "x", "x", ")"], "span_split")]:
            result = parse(doc, tokens, diagnose=True)
            self.verify_diagnosis(doc, tokens, result)
            self.assertEqual(result["divergence"]["reason"], reason)
        self.assertEqual(result["divergence"]["tree_path"], [2])
        self.assertEqual(result["divergence"]["span"], [2, 5])

    def test_deep_disagreement_among_billions(self):
        doc = {"start":"S", "rules":[["S",[n("S"), n("S"), n("S")]],
               ["S",[n("U")]], ["S",[n("V")]], ["U",["x"]], ["V",["x"]]]}
        tokens = ["x"] * 17
        result = parse(doc, tokens, diagnose=True)
        self.assertEqual(result["parse_count"], math.comb(24, 8) * 2**17 // 17)
        self.assertNotIn("forest", result)
        self.verify_diagnosis(doc, tokens, result)
        self.assertEqual(result["divergence"]["local_parse_count"], 2)

    def test_unique_and_rejected(self):
        for tokens in [[], ["x"], ["x", "y"]]:
            self.assertIsNone(parse(load("splits"), tokens, diagnose=True)["divergence"])


class DiscoveryTest(unittest.TestCase):
    def test_shortest_and_boundary(self):
        doc = load("expression")
        for bound in range(5):
            result = discover(doc, bound)
            self.assertEqual(result["status"], "length_bound")
            self.assertEqual(result["ambiguity_free_through"], bound)
            self.assertTrue(all(layer["complete"] for layer in result["layers"]))
        found = discover(doc, 5)
        self.assertEqual(found["status"], "found")
        self.assertEqual(found["tokens"], ["id", "*", "id", "*", "id"])
        self.assertEqual(found["shortest_length"], 5)
        self.assertEqual(found["ambiguity_free_through"], 4)
        self.assertEqual(found["analysis"], parse(doc, found["tokens"], diagnose=True))
        self.assertEqual(found["examined"], sum(layer["examined"] for layer in found["layers"]))
        self.assertEqual(found, discover(doc, 5, found["candidate_limit"]))

    def test_single_word_finite_exhaustion_and_budget(self):
        doc = {"start":"S", "rules":[["S",["a"]], ["S",["b"]]]}
        limited = discover(doc, 5, 2)
        self.assertEqual((limited["status"], limited["next_unchecked"]), ("budget_exhausted", ["b"]))
        self.assertEqual(limited["ambiguity_free_through"], 0)
        final = discover(doc, 5, 3)
        self.assertEqual((final["status"], final["ambiguity_free_through"]), ("frontier_exhausted", 1))
        self.assertEqual(discover(doc, 0, 1)["status"], "length_bound")
        dead = {"start":"S", "rules":[["S",[n("S"),"a"]], ["Unused",["b"]]]}
        self.assertEqual(discover(dead, 5, 1)["status"], "frontier_exhausted")
        with patch("discover.parse_compiled", side_effect=ResourceLimit("test limit")):
            blocked = discover(doc, 5)
        self.assertEqual((blocked["status"], blocked["next_unchecked"]), ("parser_limit", []))
        self.assertEqual(blocked["ambiguity_free_through"], -1)

    def test_independent_shortest_search(self):
        rng = random.Random(1361)
        found = missed = 0
        for case in range(30):
            rules = []
            for lhs in ("S", "T"):
                choices = [["a"], ["b"], [n("S"), "a"], ["b", n("T")],
                           [n("S"), n("T")], ["a", n("S"), "a"]]
                if lhs == "S":
                    choices.append([n("T")])
                rules.extend([lhs, rhs] for rhs in rng.sample(choices, 3))
            doc = {"start":"S", "rules":rules}
            target = None
            for length in range(5):
                for word in itertools.product(["a","b"], repeat=length):
                    if exhaustive(doc, list(word)) > 1 and target is None:
                        target = list(word)
            with self.subTest(case=case):
                result = discover(doc, 4)
                if target is None:
                    missed += 1
                    self.assertIn(result["status"], ["length_bound", "frontier_exhausted"])
                else:
                    found += 1
                    self.assertEqual(result["tokens"], target)
                    self.assertEqual(result["shortest_length"], len(target))
                    for tree in result["analysis"]["witnesses"]:
                        check_tree(self, doc, target, tree)
                    self.assertNotEqual(*result["analysis"]["witnesses"])
        self.assertTrue(found and missed)

    def test_validation_and_cli(self):
        for bound, limit in [(-1, 10), (129, 10), (1, 0), (1, True)]:
            with self.assertRaises(InputError):
                discover(load("splits"), bound, limit)
        cmd = [sys.executable, "-B", str(BASE / "discover.py")]
        grammar_file = str(BASE / "examples/splits.json")
        for bound, limit, code, status in [(3, 4, 0, "found"), (2, 4, 1, "length_bound"),
                                           (3, 3, 3, "budget_exhausted")]:
            proc = subprocess.run(cmd+[grammar_file,"--max-length",str(bound),"--limit",str(limit)],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, code)
            self.assertEqual(json.loads(proc.stdout)["status"], status)
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "empty-rule.json"
            file.write_text('{"start":"S","rules":[["S",[]]]}')
            proc = subprocess.run(cmd+[str(file),"--max-length","3"], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("epsilon", proc.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
