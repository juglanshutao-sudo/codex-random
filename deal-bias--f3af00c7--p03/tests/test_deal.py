import csv
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from fractions import Fraction
from itertools import permutations
from math import comb, factorial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import deal_bias as db


def packet_oracle(deck, template, q):
    """Cut first, then follow a physical pile-drop tree with exact branch probabilities."""
    outcome = Counter()
    def walk(left, right, hand, mass):
        n = len(left) + len(right)
        if n == 0:
            outcome[hand] += mass
            return
        seat = "ABC".index(template[len(deck) - n])
        for side, pile in enumerate((left, right)):
            if pile:
                updated = list(hand)
                updated[seat] += pile[0] == "R"
                walk(left[1:] if side == 0 else left, right[1:] if side == 1 else right,
                     tuple(updated), mass * Fraction(len(pile), n))
    for k in range(len(deck) + 1):
        walk(deck[:k], deck[k:], (0, 0, 0), comb(len(deck), k)*q**k*(1-q)**(len(deck)-k))
    return +outcome


class Models(unittest.TestCase):
    def test_fair_against_labeled_permutations(self):
        deck = "RBRRBB"
        counts = Counter()
        for order in permutations(range(len(deck))):
            counts[tuple(sum(deck[order[j]] == "R" for j in (i,i+3)) for i in range(3))] += 1
        self.assertEqual({x: Fraction(v, factorial(6)) for x,v in counts.items()}, db.uniform(deck))

    def test_biased_physical_oracle(self):
        deck = "RRBRBB"
        for rule, template in db.rules_for(deck, "CABACB").items():
            layers = db.cut_layers(deck, {rule: template})[rule]
            for q in (Fraction(0), Fraction(1,5), Fraction(1,2), Fraction(4,5), Fraction(1)):
                self.assertEqual(db.law(layers, q), packet_oracle(deck, template, q))

    def test_layers_and_endpoint_laws(self):
        rules = db.rules_for(db.DEFAULT)
        for rule, layers in db.cut_layers(db.DEFAULT, rules).items():
            self.assertEqual([sum(x.values()) for x in layers], [comb(12,k) for k in range(13)])
            identity = tuple(rules[rule][:6].count(s) for s in "ABC")
            for q in (Fraction(0), Fraction(1)):
                self.assertEqual(db.law(layers,q), {identity: 1})
            for q in db.GRID:
                actual = db.law(layers, q)
                self.assertEqual(sum(actual.values()), 1)
                for seat in range(3):
                    self.assertLessEqual(db.tv(db.marginal(actual,seat), db.marginal(db.uniform(db.DEFAULT),seat)),
                                         db.tv(actual, db.uniform(db.DEFAULT)))

    def test_single_color(self):
        deck = "BBBBBB"
        for layers in db.cut_layers(deck, db.rules_for(deck)).values():
            self.assertEqual(db.tv(db.law(layers, Fraction(1,3)), db.uniform(deck)), 0)

    def test_cli_errors_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "small"
            command = [sys.executable, str(ROOT / "deal_bias.py"), "--out", str(dst)]
            for bad in (["--q", "1/0"], ["--q", "-1"], ["--deck", "RB"], ["--template", "AAA"]):
                self.assertEqual(subprocess.run(command + bad, capture_output=True).returncode, 2)
                self.assertFalse(dst.exists())
            arguments = ["--deck","RRRBBB","--template","CABACB","--q","0.5","--no-reverse"]
            subprocess.run(command + arguments, check=True, capture_output=True)
            with (dst / "rank.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 4)
            self.assertEqual({r["q"] for r in rows}, {"1/2"})
            old = (dst / "report.md").read_bytes()
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)
            self.assertEqual(old, (dst / "report.md").read_bytes())


if __name__ == "__main__":
    unittest.main()
