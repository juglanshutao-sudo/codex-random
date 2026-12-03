"""Exact small-tree baseline for the grammar S -> S S (.4) | 'a' (.6)."""
from fractions import Fraction as Q


def tree_weights(n):
    if n == 1:
        yield Q(3, 5)
    for left in range(1, n):
        for a in tree_weights(left):
            for b in tree_weights(n - left):
                yield Q(2, 5) * a * b


if __name__ == "__main__":
    for n in range(1, 7):
        trees = list(tree_weights(n))
        print(n, len(trees), sum(trees))
