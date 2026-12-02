"""Compare production hull and frontier with direct exact interpolation and all paths."""
import itertools
import random
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import core


def direct_table(points):
    result = {}
    for i, j in itertools.combinations(range(len(points)), 2):
        a, b = points[i]
        c, d = points[j]
        residuals = []
        for x, y in points[i:j + 1]:
            fitted = ((c - x) * b + (x - a) * d) / (c - a)
            residuals.append(abs(fitted - y))
        result[i, j] = max(residuals)
    return result


def all_paths(n, table):
    for k in range(2, n + 1):
        for split in itertools.combinations(range(1, n - 1), k - 2):
            knots = (0, *split, n - 1)
            yield k, max(table[a, b] for a, b in zip(knots, knots[1:]))


def check(points, counts):
    n = len(points)
    table = direct_table(points)
    actual = core.shortcut_costs(points)
    for (i, j), expected in table.items():
        assert actual[i][j] == expected, (i, j, points)
    counts["exact_chords"] += len(table)
    paths = sorted(all_paths(n, table))
    counts["candidate_paths"] += len(paths)
    for k, got in enumerate(core.frontier(points, n), 2):
        assert got == tuple(sorted(set(got))) and (got[0], got[-1]) == (0, n - 1)
        assert (max(table[a,b] for a,b in zip(got, got[1:])), len(got)) == min(
            (loss, used) for used, loss in paths if used <= k)
        counts["budgets"] += 1
    for eps in sorted(set([F(0), table[0,n-1] / 2, table[0,n-1]])):
        got = core.optimal(points, eps)
        assert min(k for k, loss in paths if loss <= eps) == len(got)
        for path in (got, core.greedy(points, eps)):
            assert max(table[a,b] for a,b in zip(path, path[1:])) <= eps
        counts["tolerances"] += 1
    counts["traces"] += 1


def main():
    counts = Counter()
    rng = random.Random(71260831)
    for rep in range(60):
        size = 5 + rep % 5
        # Changing one or both denominator bit lengths forces independent axis
        # fallbacks. Include large origins, repeats in Y and near-collinearity.
        ax = (1 << 277) + 13 if rep % 4 >= 2 else 13
        ay = (1 << 281) - 27 if rep % 4 in (1,3) else 29
        xs = [F(10**22)]
        for _ in range(1, size):
            xs.append(xs[-1] + F(rng.randint(1, 12), ax))
        if rep % 3 == 0:
            ys = [F(-19, ay) for _ in xs]
            if rep % 2:
                ys[size // 2] += F(1, ay)
        elif rep % 3 == 1:
            ys = [F(-29) * x + F(rng.choice([-1, 0, 1]), ay) for x in xs]
        else:
            ys = [F(rng.randint(-21, 21), ay) for _ in xs]
        check(list(zip(xs,ys)), counts)
        # Reflection in both axes preserves raw error but swaps support directions.
        check([(-x,-y) for x,y in reversed(list(zip(xs,ys)))], counts)
    print(dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
