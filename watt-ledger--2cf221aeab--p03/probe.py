"""Independent exhaustive path oracle; recomputes each target as an exact Fraction."""
from fractions import Fraction
from itertools import product


def oracle(rows):
    eligible = [[i for i, w in enumerate(row) if w] for row in rows]
    width = len(rows[0])
    targets = [[sum(Fraction(row[i], sum(row)) for row in rows[:k])
                for i in range(width)] for k in range(1, len(rows) + 1)]
    best = None
    for path in product(*eligible):
        cost = max(abs(path[:k].count(i) - target)
                   for k, ideal in enumerate(targets, 1)
                   for i, target in enumerate(ideal))
        if best is None or cost < best:
            best = cost
    return best


if __name__ == "__main__":
    from ledger import prepare, offline
    rows = [[1, 1, 2], [1, 0, 3], [0, 2, 2]]
    dp, awards, visits = offline(*reversed(prepare(rows)))
    assert dp == oracle(rows)
    print("exact DP =", dp, "path =", awards, "enumerated oracle =", oracle(rows), "DP transitions =", visits)
