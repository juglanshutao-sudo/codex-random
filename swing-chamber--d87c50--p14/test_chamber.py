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
