import csv
from collections import Counter
from fractions import Fraction
from itertools import groupby
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import deal_bias as db
import order_sweep


class OrderProjection(unittest.TestCase):
    def matches_direct_deal(self, deck, group):
        rules = db.rules_for(deck)
        kernels = db.cut_layers(deck, {r: rules[r] for r in ("cyclic", "snake")})
        fair = db.uniform(deck)
        for _,q,snake,cyclic,delta,winner in group:
            self.assertEqual(snake, db.tv(db.law(kernels["snake"], q), fair))
            self.assertEqual(cyclic, db.tv(db.law(kernels["cyclic"], q), fair))
            self.assertEqual(delta, snake - cyclic)
            expected = "tie" if snake == cyclic else "snake" if snake < cyclic else "cyclic"
            self.assertEqual(winner, expected)

    def test_all_six_card_direct(self):
        rows = list(order_sweep.orders(6, (Fraction(0), *db.PRIMARY, Fraction(1))))
        self.assertEqual(len(rows), 20 * 5)
        for deck, group in groupby(rows, key=lambda r: r[0]):
            self.matches_direct_deal(deck, group)

    def test_shipped_all_orders_and_sampled_direct_laws(self):
        with (ROOT / "examples/all-orders/orders.csv").open() as f:
            expected = [tuple(r) for r in list(csv.reader(f))[1:]]
        rows = list(order_sweep.orders())
        self.assertEqual(expected, [tuple(map(str, r)) for r in rows])
        stats = {(deck, q): (s, c) for deck,q,s,c,d,w in rows}
        self.assertEqual(len(stats), 924 * 3)
        for (deck, q), pair in stats.items():
            complement = deck.translate(str.maketrans("RB","BR"))
            self.assertEqual(stats[complement, q], pair)
        counts = Counter((q, w) for deck,q,s,c,d,w in rows)
        self.assertEqual([counts[q,"snake"] for q in db.PRIMARY], [264,402,264])
        self.assertEqual([counts[q,"cyclic"] for q in db.PRIMARY], [660,522,660])
        for i, (deck, group) in enumerate(groupby(rows, key=lambda r:r[0])):
            if i % 71 == 0 or deck in ("RB"*6, db.DEFAULT):
                self.matches_direct_deal(deck, group)
