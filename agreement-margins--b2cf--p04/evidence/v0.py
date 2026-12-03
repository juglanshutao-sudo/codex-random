"""V0: recompute chance probabilities directly from paired individual ratings."""
from fractions import Fraction as F
from itertools import product


def item_scores(items):
    left, right = zip(*items)
    n = len(items)
    observed = F(sum(x == y for x, y in items), n)
    cohen = F(sum(x == y for x, y in product(left, right)), n * n)
    labels = left + right
    gwet = F(sum(x != y for x, y in product(labels, repeat=2)), 4 * n * n)
    return tuple(None if e == 1 else (observed - e) / (1 - e) for e in (cohen, gwet))


if __name__ == "__main__":
    u = [(0, 1), (0, 0), (0, 0)]
    v = [(1, 1), (0, 1), (0, 0)]
    for batch in (u, v, [(1, 1)]):
        print(batch, *(str(value) for value in item_scores(batch)))
    assert item_scores(u) == (0, F(7, 13))
    assert item_scores(v) == (F(2, 5), F(1, 3))
    assert item_scores([(1, 1)]) == (None, 1)
