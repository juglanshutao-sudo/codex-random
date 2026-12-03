"""Independent slab-interval oracle. No grid-walk or fast geometry imports."""
from fractions import Fraction


def clip(start, end, cell):
    lo, hi = Fraction(0), Fraction(1)
    for origin, dest, edge in zip(start, end, cell):
        delta = dest - origin
        center = Fraction(2 * origin + 1, 2)
        if delta == 0:
            if not edge < center < edge + 1:
                return None
            continue
        a, b = sorted(((edge - center) / delta, (edge + 1 - center) / delta))
        lo, hi = max(lo, a), min(hi, b)
        if hi < lo:
            return None
    return lo, hi


def earliest(intervals, policy):
    hits = [(bounds[0], cell) for cell, bounds in intervals
            if bounds is not None and (policy == 'closed' or bounds[0] < bounds[1])]
    if not hits:
        return None
    when = min(t for t, _ in hits)
    return when, tuple(sorted(cell for t, cell in hits if t == when))
