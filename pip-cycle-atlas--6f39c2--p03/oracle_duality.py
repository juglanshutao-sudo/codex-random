"""Predeclared complement check. No production code imports or bitset counts."""
import csv
import sys
from collections import Counter, defaultdict
from itertools import combinations


def census(dice):
    n = len(dice)
    delta = [[0] * n for _ in dice]
    for i, j in combinations(range(n), 2):
        net = sum((x > y) - (x < y) for x in dice[i] for y in dice[j])
        delta[i][j], delta[j][i] = net, -net
    hist = Counter()
    for i, j, k in combinations(range(n), 3):
        edges = delta[i][j], delta[j][k], delta[k][i]
        if min(edges) > 0 or max(edges) < 0:
            hist[min(map(abs, edges))] += 1
    return delta, hist


def by_sum(universe, count):
    groups = defaultdict(list)
    for die in combinations(sorted(universe), count):
        groups[sum(die)].append(die)
    return groups


def rows():
    for cap in (7, 9, 11, 12):
        universe = set(range(1, cap + 1))
        for d in range(1, cap // 2 + 1):
            duals = by_sum(universe, cap - d)
            for budget, dice in sorted(by_sum(universe, d).items()):
                expected = duals[sum(universe) - budget]
                image = [tuple(sorted(universe.difference(a))) for a in dice]
                bijection = set(image) == set(expected) and len(image) == len(expected)
                a, ha = census(dice)
                b, hb = census(image)
                missed = sum(a[i][j] != b[i][j] for i, j in combinations(range(len(dice)), 2))
                hist_text = '|'.join(f'{key}={ha[key]}' for key in sorted(ha))
                yield [cap, d, budget, len(dice), len(dice) * (len(dice) - 1) // 2,
                       int(not bijection), missed, int(ha != hb), hist_text]


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['M', 'd', 'S', 'dice', 'pairs', 'failed_bijection',
                  'edge_mismatches', 'failed_spectrum', 'histogram'])
    out.writerows(rows())
