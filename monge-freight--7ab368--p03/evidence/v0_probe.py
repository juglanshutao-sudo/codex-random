"""Frozen 3x3 pilot, restricted to positive marginals from 1 to 4, total 7."""
from collections import Counter
from itertools import product
import json

C = ((0, 5, 4), (1, 0, 1), (4, 1, 0))
margins = [r for r in product(range(1, 5), repeat=3) if sum(r) == 7]


def plans(a, b):
    if len(a) == 1:
        yield (b,)
        return
    for row in product(*(range(v + 1) for v in b)):
        if sum(row) == a[0]:
            remaining = tuple(y - x for x, y in zip(row, b))
            for tail in plans(a[1:], remaining):
                yield (row,) + tail


def nw(a, b):
    a, b = list(a), list(b)
    out = [[0] * 3 for _ in a]
    for i, j in product(range(3), repeat=2):
        out[i][j] = min(a[i], b[j])
        a[i] -= out[i][j]
        b[j] -= out[i][j]
    return out


def cost(x):
    return sum(C[i][j] * x[i][j] for i, j in product(range(3), repeat=2))


if __name__ == '__main__':
    gaps = Counter()
    for a, b in product(margins, repeat=2):
        gaps[cost(nw(a, b)) - min(map(cost, plans(a, b)))] += 1
    print(json.dumps(dict(pairs=len(margins)**2, gap_counts=dict(sorted(gaps.items())))))
