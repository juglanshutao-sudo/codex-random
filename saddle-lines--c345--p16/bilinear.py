"""Certified chords for one branch of a bilinear level in unit-cell coordinates."""


def branch_points(values, level, start, end, error):
    """Return interior vertices in order. The end points come from the cell edges."""
    a, se, ne, nw = (value - level for value in values)
    b, c = se - a, nw - a
    d = a - se + ne - nw
    u0, v0 = start
    u1, v1 = end
    if not d or u0 == u1 or v0 == v1:
        return []
    if a*d == b*c:
        # A factored level can turn at the crossing when an entire edge is zero.
        return [(-c/d, -b/d)]

    # Choose one independent coordinate for the whole arc. Between the two
    # endpoints its linear denominator has constant sign (the arc has no pole).
    swap = abs(v1-v0) > abs(u1-u0)
    if swap:
        b, c = c, b
        start, end = (v0, u0), (v1, u1)
    stack = [(start, end, 0)]
    interior = []
    while stack:
        (p0, h0), (p1, h1), depth = stack.pop()
        g0, g1 = c+d*p0, c+d*p1
        if g0*g1 <= 0:
            raise ValueError("level branch crosses a pole inside the cell")
        # For t in (0,1) the same-parameter ordinate error equals
        # |(g1-g0)(h1-h0)| / (|g0|/t + |g1|/(1-t)).
        bound = abs((g1-g0)*(h1-h0)) / (abs(g0)+abs(g1))
        if bound <= error:
            if (p1, h1) != end:
                interior.append((h1, p1) if swap else (p1, h1))
            continue
        if depth >= 96 or len(interior) + len(stack) >= 16384:
            raise ValueError("curve refinement limit reached; increase --curve-error")
        mid = (p0+p1) / 2
        point = (mid, -(a+b*mid)/(c+d*mid))
        stack.append((point, (p1, h1), depth+1))
        stack.append(((p0, h0), point, depth+1))
    return interior
