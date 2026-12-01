"""Exact subset DP via original-graph paths through already eliminated vertices."""

LIMIT = 14


def _degree(masks, removed, pivot):
    discovered = masks[pivot]
    pending = discovered & removed
    while pending:
        vertex = pending & -pending
        pending ^= vertex
        adjacent = masks[vertex.bit_length()-1]
        pending |= adjacent & removed & ~discovered
        discovered |= adjacent
    return (discovered & ~removed & ~(1 << pivot)).bit_count()


def exact(graph):
    """Return independent optimal orders for added edges and peak scalar front."""
    n = graph.n
    if n > LIMIT:
        raise ValueError(f"exact solver supports at most {LIMIT} vertices")
    masks = [0]*n
    for u, v in graph.edges:
        masks[u] |= 1 << v
        masks[v] |= 1 << u
    full = (1 << n)-1
    degree_sum = [0]*(full+1)
    peak = [0]*(full+1)
    fill_first = [-1]*(full+1)
    peak_first = [-1]*(full+1)
    for removed in range(full-1, -1, -1):
        degree_sum[removed] = peak[removed] = n*n+1
        candidates = full ^ removed
        while candidates:
            bit = candidates & -candidates
            candidates ^= bit
            v = bit.bit_length()-1
            successor = removed | bit
            degree = _degree(masks, removed, v)
            total = degree + degree_sum[successor]
            width = max(1+degree, peak[successor])
            if total < degree_sum[removed]:
                degree_sum[removed] = total
                fill_first[removed] = v
            if width < peak[removed]:
                peak[removed] = width
                peak_first[removed] = v

    def witness(choices):
        order, removed = [], 0
        while removed != full:
            v = choices[removed]
            order.append(v)
            removed |= 1 << v
        return order

    return {"fill": {"value": degree_sum[0]-len(graph.edges), "order": witness(fill_first)},
            "peak": {"value": peak[0], "order": witness(peak_first)}}
