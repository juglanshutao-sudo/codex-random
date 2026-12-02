"""Exact, closed-endpoint alignment for finite, equal-length scalar series."""

from dataclasses import dataclass
from math import inf, isfinite
from statistics import fmean


@dataclass
class Alignment:
    path: list[tuple[int, int]]  # reference index, query index
    squared_cost: float
    cells: int

    def reference_times(self, n):
        totals = [0] * n
        counts = [0] * n
        for i, j in self.path:
            totals[j] += i
            counts[j] += 1
        return [total / count for total, count in zip(totals, counts)]


def validate(reference, query):
    if len(reference) != len(query) or not reference:
        raise ValueError("expected nonempty series with equal lengths")
    try:
        finite = all(isfinite(x) for series in (reference, query) for x in series)
    except OverflowError:
        finite = False
    if not finite:
        raise ValueError("both series must contain finite float values")


def squared_difference(x, y):
    # Positive infinite cost can be ignored if a finite DTW path bypasses it.
    try:
        return (float(x) - float(y)) ** 2
    except OverflowError:
        return inf


def checked_cost(cost):
    if not isfinite(cost):
        raise ValueError("minimum squared cost exceeds the finite float range")
    return cost


def linear(reference, query):
    validate(reference, query)
    n = len(reference)
    cost = checked_cost(sum(squared_difference(x, y) for x, y in zip(reference, query)))
    return Alignment([(j, j) for j in range(n)], cost, n)


def dtw(reference, query, radius=None):
    """Minimize sum of squared residuals; ties prefer diagonal, up, then left."""
    validate(reference, query)
    n = len(reference)
    if radius is None:
        radius = n - 1
    if isinstance(radius, bool) or not isinstance(radius, int) or radius < 0:
        raise ValueError("radius must be a nonnegative integer")
    # Only the previous and current cost rows exist. One byte per searched cell
    # stores the direction for the path reconstruction, including band edges.
    prev_start, previous = 0, []
    parents = []
    cells = 0
    for i, x in enumerate(reference):
        start = max(0, i - radius)
        stop = min(n, i + radius + 1)
        costs, directions = [], bytearray()
        for j in range(start, stop):
            local = squared_difference(x, query[j])
            cells += 1
            if i == j == 0:
                costs.append(local)
                directions.append(0)
                continue
            k = j - prev_start
            diag = previous[k - 1] if 0 <= k - 1 < len(previous) else inf
            up = previous[k] if 0 <= k < len(previous) else inf
            left = costs[-1] if costs else inf
            best = min(diag, up, left)
            costs.append(local + best)
            directions.append(0 if best == diag else 1 if best == up else 2)
        parents.append((start, directions))
        prev_start, previous = start, costs

    final_cost = checked_cost(previous[-1])
    i = j = n - 1
    path = [(i, j)]
    while i or j:
        start, row = parents[i]
        move = row[j - start]
        if move != 2:
            i -= 1
        if move != 1:
            j -= 1
        path.append((i, j))
    path.reverse()
    return Alignment(path, final_cost, cells)


def error_stats(truth, estimated):
    errors = [abs(a - b) for a, b in zip(truth, estimated, strict=True)]
    return fmean(errors), max(errors)
