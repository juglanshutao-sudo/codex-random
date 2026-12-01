"""Exhaustive labelled-ballot oracle and analytic/randomization invariants."""
import unittest
from collections import Counter
from fractions import Fraction
from itertools import permutations, product
from math import comb

from circuit import CATEGORIES, RANKINGS, census, classify, describe, profiles


def oracle(ballots):
    """Build the full directed graph from each ballot's text, separate from margin formulas."""
    wins = {c: set() for c in 'ABC'}
    for x, y in permutations('ABC', 2):
        if sum(b.index(x) < b.index(y) for b in ballots) * 2 > len(ballots):
            wins[x].add(y)
    if any(len(v) == 2 for v in wins.values()):
        return 'strict_winner'
    if all(len(v) == 1 for v in wins.values()):
        return 'cycle'
    return 'unresolved_tie'


class Validation(unittest.TestCase):
    def test_ordered_ballots(self):
        for n in range(1, 6):
            categories = Counter()
            for ballots in product(RANKINGS, repeat=n):
                expected = oracle(ballots)
                hist = tuple(ballots.count(r) for r in RANKINGS)
                self.assertEqual(classify(hist)[0], expected)
                categories[expected] += 1
            row = census(n)[0][0]
            self.assertEqual({e: row[e] for e in CATEGORIES}, {e: categories[e] for e in CATEGORIES})

    def test_all_sizes(self):
        for n in range(1, 16):
            rows, _ = census(n)
            for r in rows:
                self.assertEqual(r['cycle'], r['forward_cycle'] + r['reverse_cycle'])
                self.assertEqual(r['forward_cycle'], r['reverse_cycle'])
            if n % 2:
                expected = Fraction((n+7)*(n-1), 16*(n+2)*(n+4))
                self.assertEqual(Fraction(rows[1]['cycle_probability']), expected)
                self.assertTrue(all(r['unresolved_tie'] == 0 for r in rows))

    def test_compositions(self):
        for n in range(1, 9):
            hist = list(profiles(n))
            self.assertEqual(len(set(hist)), comb(n+5,5))
            self.assertTrue(all(sum(c) == n and min(c) >= 0 for c in hist))

    def test_relabel_and_reverse(self):
        for n in (4, 5, 6):
            for hist in profiles(n):
                event = classify(hist)[0]
                for order in permutations('ABC'):
                    names = str.maketrans('ABC', ''.join(order))
                    relabelled = {r.translate(names): c for r, c in zip(RANKINGS, hist)}
                    self.assertEqual(classify([relabelled[r] for r in RANKINGS])[0], event)
                reversed_counts = dict(zip((r[::-1] for r in RANKINGS), hist))
                reversed_event = classify([reversed_counts[r] for r in RANKINGS])[0]
                self.assertEqual(reversed_event == 'cycle', event == 'cycle')

    def test_reversal_can_change_strict_winner_existence(self):
        self.assertEqual(describe([1,0,1,0,0,0])['event'], 'unresolved_tie')
        self.assertEqual(describe([0,0,0,0,1,1])['strict_winner'], 'C')

    def test_edge_profiles(self):
        self.assertEqual(describe([1,0,0,1,1,0])['event'], 'cycle')
        self.assertEqual(describe([1,0,0,0,0,1])['event'], 'unresolved_tie')
        self.assertEqual(describe([1,1,0,0,0,0])['strict_winner'], 'A')
        with self.assertRaises(ValueError):
            describe([0]*6)
        with self.assertRaises(ValueError):
            describe([-1,1,1,1,1,1])


if __name__ == '__main__':
    unittest.main(verbosity=2)
