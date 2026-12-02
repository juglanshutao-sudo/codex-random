import itertools
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oracle import enumerate_stable
from stable_pair import partner_options, read_json, solve


class PartnerTests(unittest.TestCase):
    def check_all_people(self, market):
        stable = enumerate_stable(market)["stable"]
        for side in market:
            base = dict(solve(market, side)["pairs"])
            for person in market[side]:
                result = partner_options(market, side, person)
                def partner(pairs):
                    mapping = dict(pairs if side == "left" else ((r, l) for l, r in pairs))
                    return mapping.get(person)
                possible = {partner(solution) for solution in stable}
                got = {row["partner"] for row in result["options"] if row["status"] == "attainable"}
                self.assertEqual(got, possible - {None})
                self.assertEqual(result["can_be_unmatched"], None in possible)
                if result["can_be_unmatched"]:
                    self.assertIn(result["unmatched_witness"], stable)
                    self.assertIsNone(partner(result["unmatched_witness"]))
                for row in result["options"]:
                    if row["status"] == "attainable":
                        self.assertIn(row["witness"], stable)
                        self.assertEqual(partner(row["witness"]), row["partner"])
                        updated = base.copy()
                        for change in row["changed_left"]:
                            self.assertEqual(updated[change["left"]], change["before"])
                            updated[change["left"]] = change["after"]
                        self.assertEqual(updated, dict(row["witness"]))

    def test_all_two_by_two(self):
        names = ("A", "B")
        options = [list(p) for k in range(3) for p in itertools.permutations(names, k)]
        for four in itertools.product(options, repeat=4):
            self.check_all_people({"left": dict(zip(names, four[:2])), "right": dict(zip(names, four[2:]))})

    def test_irregular_markets(self):
        rng = random.Random(8653)
        for _ in range(200):
            left = list("ABCD")[:rng.randrange(5)]
            right = list("ABCD")[:rng.randrange(5)]
            def lists(people, other):
                return {p: rng.sample(other, rng.randrange(len(other)+1)) for p in people}
            self.check_all_people({"left": lists(left, right), "right": lists(right, left)})

    def test_rank_gap_and_interior(self):
        profile = read_json(ROOT / "fixtures/partner-gap.json")
        self.check_all_people(profile)
        result = partner_options(profile, "left", "A")
        statuses = [row["status"] for row in result["options"]]
        self.assertEqual(statuses, ["attainable", "unattainable", "attainable", "attainable"])
        self.assertTrue(result["options"][1]["unmatched_required"]["left"])

    def test_outside_enumeration_bound(self):
        people = [f"p{i:02d}" for i in range(15)]
        market = {"left": {p: people[:] for p in people}, "right": {p: people[:] for p in people}}
        result = partner_options(market, "right", "p08")
        self.assertEqual([r["partner"] for r in result["options"] if r["status"] == "attainable"], ["p08"])
        with self.assertRaisesRegex(ValueError, "没有参与者"):
            partner_options(market, "left", "missing")
