import itertools
import math
import random
import unittest

from chamber import analyze


def brute(weights, quota):
    """Two separate definitions: remove a member; watch a roll call."""
    n = len(weights)
    swings = [0] * n
    pivots = [0] * n
    histogram = [[0] * n for _ in weights]
    for size in range(1, n + 1):
        for members in itertools.combinations(range(n), size):
            votes = sum(weights[i] for i in members)
            if votes >= quota:
                for i in members:
                    if votes - weights[i] < quota:
                        swings[i] += 1
                        histogram[i][size - 1] += 1
    for order in itertools.permutations(range(n)):
        votes = 0
        for i in order:
            votes += weights[i]
            if votes >= quota:
                pivots[i] += 1
                break
    return swings, pivots, histogram


def voters(weights):
    return [(f'District {i+1}', w) for i, w in enumerate(weights)]


class Correctness(unittest.TestCase):
    def compare(self, weights, quota):
        members = voters(weights)
        rows = analyze(members, quota)['members']
        swings, pivots, histogram = brute(weights, quota)
        self.assertEqual([r['swings'] for r in rows], swings)
        self.assertEqual([r['pivotal_orders'] for r in rows], pivots)
        self.assertEqual([r['swings_by_predecessor_count'] for r in rows], histogram)
        self.assertEqual(sum(pivots), math.factorial(len(weights)))
        for row in rows:
            witness = row['witness']
            if row['swings'] == 0:
                self.assertIsNone(witness)
                continue
            before, after = witness['losing'], witness['winning']
            self.assertEqual(len(before), len(set(before)))
            self.assertNotIn(row['name'], before)
            self.assertEqual(after, before + [row['name']])
            self.assertEqual(witness['before_weight'], sum(dict(members)[v] for v in before))
            self.assertEqual(witness['after_weight'], sum(dict(members)[v] for v in after))
            self.assertLess(witness['before_weight'], quota)
            self.assertGreaterEqual(witness['after_weight'], quota)

    def test_all_small_triples(self):
        for w in itertools.combinations_with_replacement(range(5), 3):
            for q in range(1, sum(w) + 1):
                with self.subTest(w=w, q=q):
                    self.compare(w, q)

    def test_random_larger_games(self):
        rng = random.Random(462)
        for n in range(4, 8):
            for _ in range(8):
                w = [rng.randrange(1, 10) for _ in range(n)]
                self.compare(w, rng.randint(1, sum(w)))

    def test_two_indices_differ(self):
        rows = analyze(voters([2,1,1]), 3)['members']
        self.assertEqual([r['banzhaf'] for r in rows], ['3/5','1/5','1/5'])
        self.assertEqual([r['shapley_shubik'] for r in rows], ['2/3','1/6','1/6'])
        self.assertEqual([r['absolute_banzhaf'] for r in rows], ['3/4','1/4','1/4'])
        self.assertEqual([r['veto'] for r in rows], [True, False, False])

    def test_single_player_and_zero_weight(self):
        self.compare([6], 1)
        self.compare([0,0,6], 6)


class DualBoundary(unittest.TestCase):
    def test_18_districts_at_both_quota_extremes(self):
        # Here each integer subtotal uniquely identifies its coalition as a bit mask.
        weights = [1 << i for i in range(18)]
        total = sum(weights)
        members = voters(weights)
        for q in [1, 4, total - 3, total]:
            rows = analyze(members, q)['members']
            for i, row in enumerate(rows):
                w = weights[i]
                counts = [0] * 18
                for mask in range(max(0, q-w), q):
                    if not mask & w:
                        counts[mask.bit_count()] += 1
                self.assertEqual(row['swings_by_predecessor_count'], counts)
                pivots = sum(c * math.factorial(k) * math.factorial(17-k) for k, c in enumerate(counts))
                self.assertEqual(row['pivotal_orders'], pivots)
                wit = row['witness']
                if any(counts):
                    before = wit['losing']
                    self.assertNotIn(members[i][0], before)
                    self.assertEqual(len(set(before)), len(before))
                    self.assertEqual(wit['winning'], before + [members[i][0]])
                    self.assertEqual(wit['before_weight'], sum(dict(members)[name] for name in before))
                    self.assertEqual(wit['after_weight'], wit['before_weight'] + w)
                    self.assertLess(wit['before_weight'], q)
                    self.assertGreaterEqual(wit['after_weight'], q)
                else:
                    self.assertIsNone(wit)


class SweepReuse(unittest.TestCase):
    def test_counts_match_brute_and_build_once_per_positive_weight_member(self):
        from unittest.mock import patch
        from fractions import Fraction
        import chamber
        from swing import sweep_rows
        weights = [0, 1, 3, 7, 8]
        members = voters(weights)
        for first, last in [(1, 8), (4, 15), (15, 19), (19, 19)]:
            with patch.object(chamber, 'predecessor_table', wraps=chamber.predecessor_table) as builds:
                rows = list(sweep_rows(members, first, last))
            self.assertEqual(builds.call_count, 4)
            expected = []
            for q in range(first, last + 1):
                swings, pivots, _ = brute(weights, q)
                for i, (name, weight) in enumerate(members):
                    expected.append((q, name, weight, swings[i], str(Fraction(swings[i], sum(swings))),
                                     str(Fraction(swings[i], 16)), pivots[i], str(Fraction(pivots[i], 120))))
            self.assertEqual(rows, expected)
