"""Exact time-windowed bipartite matching for a small practice contest."""
from dataclasses import dataclass


@dataclass
class Choices:
    score: tuple
    partners: set
    optional_left: set
    optional_right: set


def objective(left, right, tolerance):
    """Return (pair count, negative total minutes) in lexicographic order.

    Times are sorted. Uncrossing two feasible edges preserves cardinality,
    cannot increase their maximum distance or their total absolute distance.
    Hence one ordered optimum exists, even when crossed optima exist too.
    """
    prev = [(0, 0)] * (len(right) + 1)
    for a in left:
        row = [(0, 0)]
        for j, b in enumerate(right):
            best = max(prev[j + 1], row[-1])
            gap = abs(a - b)
            if gap <= tolerance:
                count, cost = prev[j]
                best = max(best, (count + 1, cost - gap))
            row.append(best)
        prev = row
    return prev[-1]


def options(left, right, tolerance):
    """Find all optimal partners and all endpoints which can be unpaired."""
    best = objective(left, right, tolerance)
    edges = set()
    optional_left, optional_right = set(), set()
    for i, a in enumerate(left):
        rest_left = left[:i] + left[i + 1:]
        if objective(rest_left, right, tolerance) == best:
            optional_left.add(i)
        for j, b in enumerate(right):
            gap = abs(a - b)
            if gap > tolerance:
                continue
            # Fix this edge, then optimize the rest, allowing crossed ties.
            count, cost = objective(rest_left, right[:j] + right[j + 1:], tolerance)
            if (count + 1, cost - gap) == best:
                edges.add((i, j))
    for j in range(len(right)):
        if objective(left, right[:j] + right[j + 1:], tolerance) == best:
            optional_right.add(j)
    return Choices(best, edges, optional_left, optional_right)
