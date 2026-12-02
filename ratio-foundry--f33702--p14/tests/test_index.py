from fractions import Fraction
import json
from math import comb
from pathlib import Path
import unittest

from ratio_foundry import solve


class IndexedSearch(unittest.TestCase):
    def test_deep_workshop_stock_with_complete_counts(self):
        path = Path(__file__).resolve().parents[1] / "examples/workshop-deep.json"
        doc = solve(json.loads(path.read_text()), budget=900_000)
        self.assertEqual([r["allocations"] for r in doc["by_stage"]],
                         [comb(16, s) * comb(16-s, s) for s in range(1, 6)])
        self.assertLess(doc["visits"], 900_000)

    def test_two_sided_tie_and_sub_ulp_distance(self):
        stock = {"2": 1, "3": 1}
        tied = solve(dict(stock=stock, target="13/12"))["frontier"][0]
        self.assertEqual(tied["best_ratios"], {"2/3": 1, "3/2": 1})
        perturbed = Fraction(13, 12) + Fraction(1, 10**100)
        closest = solve(dict(stock=stock, target=str(perturbed)))["frontier"][0]
        self.assertEqual(closest["best_ratios"], {"3/2": 1})
