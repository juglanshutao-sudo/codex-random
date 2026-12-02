from copy import deepcopy
from fractions import Fraction
from itertools import permutations
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from room_dividends import load, solve, verify


class RentTests(unittest.TestCase):
    def test_small_exhaustive_matchings(self):
        rng = random.Random(386)
        for n in range(1, 7):
            for _ in range(16):
                names = list(map(str, range(n)))
                v = [[rng.randint(-9, 18) for _ in names] for _ in names]
                total = rng.randrange(45)
                obj = dict(people=names, rooms=names, values_cents=v, total_cents=total)
                c = solve(obj)
                options = list(permutations(range(n)))
                values = [sum(v[i][a] for i, a in enumerate(m)) for m in options]
                self.assertEqual(c["welfare_cents"], max(values))
                self.assertEqual(c["optimal_matchings"], values.count(max(values)))
                self.assertEqual(tuple(c["assignment"]), options[values.index(max(values))])
                p = list(map(Fraction, c["prices_cents"]))
                self.assertEqual(sum(p), total)
                for i, a in enumerate(c["assignment"]):
                    self.assertGreaterEqual(v[i][a] - p[a], max(x-y for x, y in zip(v[i], p)))
                self.assertEqual(verify(obj, c), n*n)

    def test_examples(self):
        for name, state in [("locked-cent","impossible_by_congruence"),
                            ("roundable","payable"), ("subsidy","payable")]:
            obj = load(ROOT / f"examples/{name}.json")
            c = solve(obj)
            self.assertEqual(c["settlement"]["status"], state)
            self.assertEqual(c["nonnegative_prices_possible"], name != "subsidy")
            self.assertEqual(verify(obj, c), 4)

    def test_saved_and_tampered(self):
        obj = load(ROOT / "examples/courtyard.json")
        c = load(ROOT / "examples/courtyard.certificate.json")
        self.assertEqual(verify(obj, c), 9)
        for key, value in [("sum_cents", "7"), ("assignment", [0,1,1]), ("pairwise", [])]:
            bad = deepcopy(c)
            bad[key] = value
            with self.assertRaises(ValueError):
                verify(obj, bad)
