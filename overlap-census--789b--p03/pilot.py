"""V0 oracle: enumerate named ordered pairs of independent, fixed-size lists."""
import json
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import comb


def enumerate_pairs(N, group_a, first, second, odds1, odds2):
    def lists(size, odds):
        for members in combinations(range(N), size):
            group_count = sum(i < group_a for i in members)
            mass = odds.numerator ** group_count * odds.denominator ** (size - group_count)
            if mass:
                yield frozenset(members), mass

    right = list(lists(second, odds2))
    histogram = Counter()
    for xs, weight_x in lists(first, odds1):
        for ys, weight_y in right:
            histogram[len(xs & ys)] += weight_x * weight_y
    return dict(sorted(histogram.items()))


if __name__ == "__main__":
    counts = enumerate_pairs(6, 3, 2, 2, Fraction(1), Fraction(1))
    assert counts == {0: 90, 1: 120, 2: 15}
    total = sum(counts.values())
    law = {r: Fraction(weight, total) for r, weight in counts.items()}
    central = {r: Fraction(comb(2, r)*comb(4, 2-r), comb(6, 2)) for r in range(3)}
    assert law == central
    mean = sum(p * (Fraction(9, r+1)-1) for r, p in law.items())
    assert mean == 6-(6-2-2)*law[0] == Fraction(26, 5)
    aligned = enumerate_pairs(6, 3, 2, 2, Fraction(3), Fraction(3))
    opposite = enumerate_pairs(6, 3, 2, 2, Fraction(3), Fraction(1, 3))
    print(json.dumps({"N":6, "a":2, "b":2, "named_pairs":total, "counts":counts,
                      "chapman_mean":str(mean), "aligned_integer_weights":aligned,
                      "opposite_integer_weights":opposite}, indent=2))
