"""Exact minimum mean on one nonempty, cyclic strongly connected component."""
from fractions import Fraction


def component_mean(n, arcs, counts):
    # A row stores exactly k edges; None is an unreachable endpoint.
    rows = [[0] + [None] * (n - 1)]
    for _ in range(n):
        previous = rows[-1]
        current = [None] * n
        for u, v, w in arcs:
            counts["dp_scans"] += 1
            if previous[u] is None:
                continue
            cost = previous[u] + w
            if current[v] is None or cost < current[v]:
                current[v] = cost
                counts["dp_updates"] += 1
        rows.append(current)
    candidates = []
    for v, total in enumerate(rows[n]):
        if total is not None:
            candidates.append(max(
                Fraction(total - row[v], n - k)
                for k, row in enumerate(rows[:-1]) if row[v] is not None
            ))
    return min(candidates)
