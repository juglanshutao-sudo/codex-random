import csv
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from cabinet import completion_curve, quantile, report, uniform_curve

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "examples/museum.json"


class CollectionTests(unittest.TestCase):
    def test_weighted_face_enumeration(self):
        faces = (0, 1, 1, 2)
        for t, p in enumerate(completion_curve([1, 2, 1], 5)):
            wins = sum(len(set(path)) == 3 for path in itertools.product(faces, repeat=t))
            self.assertEqual(p, Fraction(wins, len(faces) ** t))

    def test_published_die_example(self):
        self.assertEqual(1 - completion_curve([1]*6, 9)[9], Fraction(1051, 1296))

    def test_uniform_chain(self):
        for n in range(1, 8):
            self.assertEqual(uniform_curve(n, 19), completion_curve([5]*n, 19))

    def test_scaling_and_permutation(self):
        base = completion_curve([1, 2, 5], 23)
        self.assertEqual(base, completion_curve([20, 50, 10], 23))

    def test_one_type_and_exact_target(self):
        self.assertEqual(quantile(completion_curve([8], 3), Fraction(1)), 1)
        curve = completion_curve([1, 1], 4)
        self.assertEqual(quantile(curve, Fraction(1, 2)), 2)
        self.assertEqual(quantile(curve, Fraction(501, 1000)), 3)
        self.assertIsNone(quantile(curve, Fraction(1)))

    def test_limited_horizon(self):
        result = report(DECK, 2, Fraction(9, 10), 3)
        self.assertEqual(result["complete"]["numerator"], "0")
        self.assertIsNone(result["budget"])

    def test_cli_json(self):
        cmd = [sys.executable, str(ROOT/"cabinet.py"), str(DECK), "--draws", "23", "--json"]
        result = json.loads(subprocess.check_output(cmd))
        self.assertEqual((result["budget"], result["uniform_budget"]), (58, 23))
        self.assertEqual(result["complete"], result["actual_at_uniform_budget"])

    def test_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "deck.json"
            for data in ([], {"cards":[]}, {"cards":[{"name":"a","weight":True}]},
                         {"cards":[{"name":"a","weight":0}]},
                         {"cards":[{"name":" a ","weight":1},{"name":"a","weight":2}]}):
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    report(path, 2, Fraction("0.9"), 3)
        with self.assertRaises(ValueError):
            completion_curve([1]*12, 500)

    def test_endpoint_rendering(self):
        cmd = [sys.executable, str(ROOT/"cabinet.py")]
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp)/"two.json"
            deck.write_text('{"cards":[{"name":"A","weight":1},{"name":"B","weight":1}]}')
            endpoint = subprocess.check_output(cmd + [str(deck), "--draws", "61", "--target",
                f"{2**60-1}/{2**60}"], text=True)
            certain = subprocess.check_output(cmd + [str(deck), "--draws", "61", "--target", "1"], text=True)
            self.assertIn(">99.9999% 且 <100%", endpoint)
            self.assertIn("真实权重  61", endpoint)
            self.assertIn("有限抽数无法保证集齐", certain)
            self.assertIn("达到 100.00%", certain)
        from cabinet import percent
        self.assertEqual(percent(Fraction(1, 10**10), 4), "<0.0001%")
        self.assertEqual(percent(Fraction(0), 4), "0.0000%")

    def test_audit_exhaustive_joint_distribution(self):
        from audit import audit
        from cabinet import fraction_from_json as number
        faces = (0, 1, 1, 2)
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp)/"three.json"
            deck.write_text(json.dumps({"cards": [{"name": str(i), "weight": w}
                                                  for i, w in enumerate((1, 2, 1))]}))
            for draws in range(7):
                result = audit(deck, draws)
                missing = [set(range(3)).difference(path) for path in itertools.product(faces, repeat=draws)]
                for k, p in enumerate(result["missing_count"]):
                    self.assertEqual(number(p), Fraction(sum(len(s) == k for s in missing), len(missing)))
                for i, card in enumerate(result["cards"]):
                    only = sum(s == {i} for s in missing)
                    self.assertEqual(number(card["only_absent"]), Fraction(only, len(missing)))
                    self.assertEqual(number(card["absent"]), Fraction(sum(i in s for s in missing), len(missing)))
                    self.assertEqual(number(card["only_absent_given_incomplete"]), Fraction(only, sum(bool(s) for s in missing)))

    def test_audit_empty_failure_and_long_budget(self):
        from audit import audit
        from cabinet import fraction_from_json as number
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp)/"one.json"
            deck.write_text('{"cards":[{"name":"A","weight":99}]}')
            self.assertIsNone(audit(deck, 1)["cards"][0]["only_absent_given_incomplete"])
        result = audit(DECK, 1000)
        self.assertEqual(sum(map(number, result["missing_count"])), 1)
        self.assertLess(number(result["missing_count"][0]), 1)
