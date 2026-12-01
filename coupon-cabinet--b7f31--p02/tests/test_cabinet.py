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
