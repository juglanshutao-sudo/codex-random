"""Evaluate the sensitivity of one ring to cyclic input origin and term order."""
from area import inspect_ring


def medoid_index(ring):
    """Exact vertex minimizing total L1 distance; O(n log n) time and O(n) space."""
    costs = [0] * len(ring)
    for axis in (0, 1):
        indices = sorted(range(len(ring)), key=lambda i: ring[i][axis])
        total = sum(ring[i][axis] for i in indices)
        left = 0
        for rank, i in enumerate(indices):
            value = ring[i][axis]
            costs[i] += rank*value-left + total-left-(len(ring)-rank)*value
            left += value
    return min(range(len(ring)), key=lambda i:(costs[i],ring[i],i))


def anchor_rows(ring):
    if len(ring)<3:
        raise ValueError("supply at least three vertex records")
    candidate = medoid_index(ring)
    for i, (x, y) in enumerate(ring):
        placed = ring[i:] + ring[:i]
        row = next(r for r in inspect_ring(placed) if r["method"] == "local_input")
        yield {"start":i, "x":x, "y":y, "medoid":int(i==candidate), **row}
