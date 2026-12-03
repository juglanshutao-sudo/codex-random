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

    def test_json_type_confusion(self):
        obj = dict(people=["P"], rooms=["R"], values_cents=[[1]], total_cents=0)
        for invalid_zero, invalid_one in [(False, True), (0.0, 1.0)]:
            for field in ("welfare_cents", "optimal_matchings", "pairwise", "settlement"):
                c = solve(obj)
                if field == "pairwise":
                    c[field][0]["room"] = invalid_zero
                elif field == "settlement":
                    c[field]["prices_cents"] = [invalid_zero]
                else:
                    c[field] = invalid_one
                with self.subTest(field=field, invalid=type(invalid_one)):
                    with self.assertRaises(ValueError):
                        verify(obj, c)

    def test_small_price_grid(self):
        # Every price at the maximin optimum is an integer multiple of 1/n.
        # With bids in [-2, 3], EF bounds every pairwise price gap by 5.
        import itertools
        rng = random.Random(12)
        for n in (2, 3):
            names = list(map(str, range(n)))
            for _ in range(15):
                v = [[rng.randint(-2, 3) for _ in names] for _ in names]
                total = rng.randint(0, 4)
                obj = dict(people=names, rooms=names, values_cents=v, total_cents=total)
                cert = solve(obj)
                a = cert["assignment"]
                best, integral = None, False
                for first in itertools.product(range(-5*n, total*n+5*n+1), repeat=n-1):
                    scaled = (*first, total*n-sum(first))
                    own = [v[i][r]*n-scaled[r] for i, r in enumerate(a)]
                    if all(own[i] >= v[i][r]*n-scaled[r] for i in range(n) for r in range(n)):
                        best = min(own) if best is None else max(best, min(own))
                        integral |= all(x % n == 0 for x in scaled)
                self.assertEqual(Fraction(cert["objective"]["minimum_net"]), Fraction(best, n))
                self.assertEqual(cert["settlement"]["status"] == "payable", integral)

    def test_farther_cents(self):
        obj = load(ROOT / "examples/farther-cents.json")
        cert = solve(obj)
        p = cert["settlement"]["prices_cents"]
        self.assertEqual(sum(p), 6)
        self.assertEqual(p[0], p[1])
        self.assertEqual(p[2], p[3])
        self.assertEqual(p[3], p[4])
        self.assertTrue(any(x not in (1,2) for x in p))
        self.assertEqual(verify(obj, cert), 25)

    def test_price_gap_excludes_all_integer_settlements(self):
        obj = load(ROOT / "examples/narrow-gap.json")
        c = solve(obj)
        self.assertEqual(c["settlement"]["status"], "impossible_by_search")
        self.assertEqual(verify(obj, c), 25)

    def test_legacy_certificate_and_maximin_claim(self):
        obj = load(ROOT / "examples/courtyard.json")
        self.assertEqual(verify(obj, load(ROOT / "evidence/v1-courtyard.json")), 9)
        c = solve(obj)
        c["objective"]["minimum_net"] = "0"
        with self.assertRaises(ValueError):
            verify(obj, c)
