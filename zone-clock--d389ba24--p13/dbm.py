"""Canonical DBM. A finite bound is (integer constant, inclusive)."""
from math import inf

ZERO = (0, True)
INF = (inf, True)


def point(size):
    return [[ZERO] * size for _ in range(size)]


def close(matrix):
    """Floyd–Warshall over strict/inclusive bounds. Return None for empty."""
    for k, via in enumerate(matrix):
        for i, row in enumerate(matrix):
            a, closed_a = row[k]
            if a == inf:
                continue
            for j, (b, closed_b) in enumerate(via):
                if b != inf:
                    row[j] = min(row[j], (a + b, closed_a and closed_b))
        if any(row[i] < ZERO for i, row in enumerate(matrix)):
            return None
    return matrix


def intersect(zone, constraints):
    matrix = [row[:] for row in zone]
    for i, j, bound in constraints:
        matrix[i][j] = min(matrix[i][j], bound)
    return close(matrix)


def future(zone, invariant):
    advanced = [row[:] for row in zone]
    for row in advanced[1:]:
        row[0] = INF
    return intersect(advanced, invariant)


def reset(zone, indices):
    origin = [0 if i in indices else i for i in range(len(zone))]
    return [[zone[a][b] for b in origin] for a in origin]


def included(zone, other):
    return all(a <= b for r, s in zip(zone, other) for a, b in zip(r, s))
