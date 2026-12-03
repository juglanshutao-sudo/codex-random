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
