import json
import math
import unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path

from parse_mass import analyze


def fixture():
    return json.loads(Path(__file__).with_name("examples").joinpath("ambiguous.json").read_text())


def trees(spec, lhs, i, j):
    """Brute-force all full trees with an explicit event list and rational weight."""
    for r in spec["rules"]:
        if lhs != r["lhs"]:
            continue
        event = (i, j, lhs, r["id"])
        p = Fraction(str(r["p"]))
        if "token" in r:
            if j == i + 1 and spec["tokens"][i] == r["token"]:
                yield p, [event]
            continue
        b, c = r["rhs"]
        for k in range(i + 1, j):
            for left, le in trees(spec, b, i, k):
                for right, re in trees(spec, c, k, j):
                    yield left * p * right, [event] + le + re


class Inference(unittest.TestCase):
    def compare(self, spec):
        weights, spans, rules = [], Counter(), Counter()
        for weight, events in trees(spec, spec["start"], 0, len(spec["tokens"])):
            weights.append(weight)
            for i, j, label, rid in events:
                spans[i, j, label] += weight
                rules[rid] += weight
        z = sum(weights)
        out = analyze(spec)
        self.assertAlmostEqual(out["partition"], float(z))
        actual = {(s["i"], s["j"], s["label"]): s["posterior"] for s in out["spans"]}
        self.assertEqual(set(spans), set(actual))
        for key, score in actual.items():
            self.assertAlmostEqual(score, float(spans[key] / z))
        for row in out["rules"]:
            self.assertAlmostEqual(row["expected"], float(rules[row["id"]] / z))

    def test_duplicate_lexical(self):
        for n in range(1, 6):
            spec = fixture()
            spec["tokens"] = ["a"] * n
            self.compare(spec)

    def test_multiple_labels_and_duplicate_binary(self):
        spec = {"start": "S", "tokens": ["x", "y"], "rules": [
            {"id": "p", "lhs": "S", "rhs": ["A", "B"], "p": .2},
            {"id": "q", "lhs": "S", "rhs": ["A", "B"], "p": .3},
            {"id": "r", "lhs": "S", "rhs": ["B", "A"], "p": .5},
            {"id": "ax", "lhs": "A", "token": "x", "p": .75},
            {"id": "ay", "lhs": "A", "token": "y", "p": .25},
            {"id": "bx", "lhs": "B", "token": "x", "p": .2},
            {"id": "by", "lhs": "B", "token": "y", "p": .8}]}
        self.compare(spec)

    def test_underflow(self):
        n = 32
        spec = fixture()
        spec["rules"][1]["p"] = "1e-400"
        spec["rules"][2].update(p=".6", token="b")
        spec["tokens"] = ["a"] * n
        row = analyze(spec)
        catalan = math.comb(2 * (n - 1), n - 1) // n
        log_z = math.log(catalan) + (n-1)*math.log(.4) - n*400*math.log(10)
        self.assertEqual(row["partition"], 0.0)
        self.assertAlmostEqual(row["log_partition"], log_z, places=8)
        self.assertAlmostEqual(row["rules"][0]["expected"], n - 1, places=7)
        self.assertAlmostEqual(row["rules"][1]["expected"], n, places=7)
        self.assertAlmostEqual(sum(s["posterior"] for s in row["spans"]), 2*n-1, places=7)

    def test_extreme_lexical_ties(self):
        tiny = "1e-10000000000000000"
        spec = {"start": "S", "tokens": ["a"], "rules": [
            {"id": "one", "lhs": "S", "token": "a", "p": tiny},
            {"id": "two", "lhs": "S", "token": "a", "p": tiny},
            {"id": "other", "lhs": "S", "token": "b", "p": 1}]}
        output = analyze(spec)
        self.assertEqual([r["expected"] for r in output["rules"]], [.5, .5, 0])

    def test_extreme_mixed_labels_and_binary_ties(self):
        tiny = "1e-10000000000000000"
        spec = {"start": "S", "tokens": ["x", "x"], "rules": [
            {"id": "ab1", "lhs": "S", "rhs": ["A", "B"], "p": tiny},
            {"id": "ab2", "lhs": "S", "rhs": ["A", "B"], "p": tiny},
            {"id": "ba", "lhs": "S", "rhs": ["B", "A"], "p": tiny},
            {"id": "else", "lhs": "S", "token": "z", "p": 1},
            {"id": "ax", "lhs": "A", "token": "x", "p": tiny},
            {"id": "az", "lhs": "A", "token": "z", "p": 1},
            {"id": "bx", "lhs": "B", "token": "x", "p": tiny},
            {"id": "bz", "lhs": "B", "token": "z", "p": 1}]}
        out = analyze(spec)
        actual = [r["expected"] for r in out["rules"]]
        for observed, expected in zip(actual, [1/3, 1/3, 1/3, 0, 1, 0, 1, 0]):
            self.assertAlmostEqual(observed, expected, places=13)
        first = {s["label"]:s["posterior"] for s in out["spans"] if s["i"] == 0 and s["j"] == 1}
        self.assertAlmostEqual(first["A"], 2/3, places=13)
        self.assertAlmostEqual(first["B"], 1/3, places=13)

    def test_no_parse(self):
        for tokens in [[], ["?"], ["a", "?"]]:
            spec = fixture()
            spec["tokens"] = tokens
            out = analyze(spec)
            self.assertEqual((out["log_partition"], out["rules"], out["spans"]), (None, None, None))

    def test_invalid(self):
        for key, value in [("p", 1), ("rhs", ["S"]), ("p", -1), ("rhs", ["X", "S"]),
                           ("p", "NaN"), ("id", "leaf-two")]:
            spec = fixture()
            spec["rules"][0][key] = value
            with self.assertRaises(ValueError):
                analyze(spec)

    def test_event_oracle(self):
        spec = fixture()
        spec["tokens"] = ["a"] * 4
        mass, events = Fraction(0), Counter()
        for probability, nodes in trees(spec, "S", 0, 4):
            mass += probability
            for pos, (i, j, label, rid) in enumerate(nodes):
                # The next node in the tree's preorder is its left child.
                split = None if j-i == 1 else nodes[pos+1][1]
                events[i, j, label, rid, split] += probability
        for i in range(4):
            for j in range(i+1, 5):
                query = (i, j, "S")
                local = analyze(spec, query)["explanation"]
                targets = {key[3:]: weight for key, weight in events.items() if key[:3] == query}
                local_mass = sum(targets.values())
                estimates = {(r["id"],r["split"]):r for r in local["events"]}
                self.assertEqual(set(targets), set(estimates))
                self.assertAlmostEqual(local["posterior"], float(local_mass/mass))
                for key, weight in targets.items():
                    self.assertAlmostEqual(estimates[key]["joint"], float(weight/mass))
                    self.assertAlmostEqual(estimates[key]["conditional"], float(weight/local_mass))
                self.assertAlmostEqual(sum(e["conditional"] for e in local["events"]), 1)

    def test_cli_explanation(self):
        import subprocess
        import sys
        app = Path(__file__).with_name("parse_mass.py")
        def explain(spec, i, j, label):
            return subprocess.run([sys.executable, "-B", str(app), "-", "--explain",
                                   str(i), str(j), label], input=json.dumps(spec),
                                  text=True, capture_output=True)
        spec = fixture()
        output = explain(spec, 0, 2, "S")
        local = json.loads(output.stdout)["explanation"]
        self.assertEqual(local["status"], "present")
        self.assertAlmostEqual(local["events"][0]["joint"], .5)
        self.assertAlmostEqual(local["events"][0]["conditional"], 1)
        spec["rules"].append({"id":"other", "lhs":"T", "token":"a", "p":1})
        absent = json.loads(explain(spec, 0, 1, "T").stdout)["explanation"]
        self.assertEqual((absent["status"], absent["posterior"], absent["events"]), ("absent", 0, None))
        spec["tokens"] = ["z"]
        unparsed = json.loads(explain(spec, 0, 1, "S").stdout)["explanation"]
        self.assertEqual((unparsed["status"], unparsed["posterior"]), ("unparseable", None))
        for i, j, label in [(0, 0, "S"), (1, 2, "S"), (0, 1, "U")]:
            result = explain(spec, i, j, label)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
