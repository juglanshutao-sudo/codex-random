import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from fractions import Fraction as F
from itertools import permutations
from math import comb
from pathlib import Path

from riffle import experiment, inverse_descents
from verify_physical import physical_counts


class Tests(unittest.TestCase):
    def test_every_one_shuffle_order(self):
        for n in range(1, 7):
            counts = physical_counts(n)
            for order in permutations(range(n)):
                self.assertEqual(counts[order], comb(2+n-1-inverse_descents(order), n))

    def test_two_physical_riffles_and_projections(self):
        deck = "RBGGR"
        physical = physical_counts(len(deck))
        masses = Counter()
        for first, m in physical.items():
            for second, s in physical.items():
                masses[tuple(first[i] for i in second)] += m*s
        report = experiment(deck, players=3, rounds=2)
        layers = report["rounds"][2]["layers"]
        expected = {k: Counter() for k in layers if k != "labeled"}
        for order, mass in masses.items():
            color_word = "".join(deck[i] for i in order)
            expected["colors"][color_word] += mass
            for name, recipients in (("block",(0,0,1,1,2)), ("round",(0,1,2,0,1))):
                key = tuple(sum(c=="R" and p==j for c,p in zip(color_word,recipients)) for j in range(3))
                expected["hands_"+name][",".join(map(str,key))] += mass
        for name, exact in expected.items():
            for row in layers[name]["masses"]:
                self.assertEqual(row["shuffle_weight"],exact[row["outcome"]])

    def test_hand_hypergeometric(self):
        stats = experiment("RRBB")["rounds"][0]["layers"]["hands_block"]
        self.assertEqual([F(x["uniform_fibers"],24) for x in stats["masses"]], [F(1,6),F(4,6),F(1,6)])

    def test_rule_reversal(self):
        for deck, expected in (("RRBB",(2,1)), ("RBRB",(1,2))):
            crossing = experiment(deck, tolerance=F(1,5))["first_at_or_below"]
            self.assertEqual((crossing["hands_block"],crossing["hands_round"]),expected)

    def test_degenerate_and_threshold(self):
        self.assertEqual(experiment("B", players=1, tolerance=0)["first_at_or_below"],
                         dict.fromkeys(["labeled","colors","hands_block","hands_round"],0))
        self.assertEqual(experiment("BBGG", tolerance=0, rounds=3)["first_at_or_below"]["hands_block"],0)
        self.assertIsNone(experiment("RRBB", rounds=0)["first_at_or_below"]["labeled"])
        self.assertEqual(experiment("RRBB",tolerance=F(1,2))["first_at_or_below"]["labeled"],1)

    def test_invalid(self):
        for args in ({"deck":""},{"deck":"B"*10},{"deck":"RB","players":3},
                     {"deck":"RB","rounds":-1},{"deck":"RB","tolerance":F(-1,9)}):
            with self.assertRaises(ValueError):
                experiment(**args)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"result.json"
            cli = subprocess.run([sys.executable,"riffle.py","--deck","RRBB","--rounds","2",
                                  "--deal","round","--json",str(path)],capture_output=True,text=True,check=True)
            self.assertIn("首次达标",cli.stdout)
            data=json.loads(path.read_text())
            self.assertEqual(data["first_at_or_below"]["hands_round"],2)
            self.assertNotIn("hands_block",data["rounds"][0]["layers"])


if __name__ == "__main__":
    unittest.main()
