"""Exact treewidth by dynamic programming on eliminated vertex subsets."""
from array import array

EXACT_LIMIT = 16


def residual_neighbors(adjacency, removed, vertex):
    """Find boundary of the region reachable via eliminated internal vertices."""
    frontier = adjacency[vertex] & removed
    reached = adjacency[vertex]
    while frontier:
        bit = frontier & -frontier
        frontier ^= bit
        unseen = adjacency[bit.bit_length() - 1] & ~reached
        reached |= unseen
        frontier |= unseen & removed
    return reached & ~removed & ~(1 << vertex)


def optimal_order(adjacency):
    """Input: 0-based adjacency bit masks. Return (width, 0-based order)."""
    n = len(adjacency)
    if n > EXACT_LIMIT:
        raise ValueError(f"exact mode supports at most {EXACT_LIMIT} vertices")
    if not n:
        return -1, []
    states = 1 << n
    best = bytearray([n]) * states
    last = array("B", [0]) * states
    best[0] = 0
    full = states - 1
    for removed in range(full):
        candidates = full ^ removed
        while candidates:
            bit = candidates & -candidates
            candidates ^= bit
            vertex = bit.bit_length() - 1
            target = removed | bit
            if best[removed] >= best[target]:
                continue
            degree = residual_neighbors(adjacency, removed, vertex).bit_count()
            width = max(best[removed], degree)
            if width < best[target]:
                best[target] = width
                last[target] = vertex
    order = []
    state = full
    while state:
        vertex = last[state]
        order.append(vertex)
        state ^= 1 << vertex
    return best[full], order[::-1]
