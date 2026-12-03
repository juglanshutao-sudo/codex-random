"""Enumerate three-cell ternary tables with assigned entries and blank decoded as 0."""
from fractions import Fraction
from itertools import product
from collections import Counter
import json


def remaining_means(labels):
    """Enumerate candidate actions by target symbol and full state scan."""
    # Three symbols, uniform changes. Scale by 2^(3-hamming weight) so that
    # every conditional result is integral, even at the longest possible path.
    n = 3
    count_states = len(labels)
    scaled = [[0] * count_states for _ in range(3)]
    for s in reversed(range(count_states)):
        weight = s.bit_count()
        for m in set(range(3)) - {labels[s]}:
            candidates = [t for t in range(count_states) if s & t == s and labels[t] == m]
            if not candidates:
                continue
            cost = min(t.bit_count() for t in candidates)
            minimum = [t for t in candidates if t.bit_count() == cost]
            for i, options in enumerate(([min(minimum)], minimum, candidates)):
                best = max(scaled[i][t] << (t.bit_count() - weight - 1) for t in options)
                scaled[i][s] += (1 << (n - weight - 1)) + best
    return [Fraction(row[0], 1 << n) for row in scaled]


def census():
    counts = Counter()
    for tail in product(range(3), repeat=7):
        labels = (0,) + tail
        if len(set(labels)) != 3:
            continue
        greedy, min_best, full = remaining_means(labels)
        assert greedy <= min_best <= full
        counts["surjective"] += 1
        counts["tables_with_tie_gain"] += min_best > greedy
        counts["tables_with_extra_flip_gain"] += full > min_best
    return dict(counts)


if __name__ == "__main__":
    print(json.dumps(census(), indent=2))
