"""Gallai recursion with minimal pair closures for connected, co-connected parts."""

def positions(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


def pair_hull(rows, scope, a, b):
    """Minimal module of the induced scope containing a,b."""
    known = (1 << a) | (1 << b)
    pending = 1 << b
    while pending and known != scope:
        low = pending & -pending
        pending ^= low
        v = low.bit_length() - 1
        # Every outside vertex where a and v disagree must join the hull.
        new = (rows[a] ^ rows[v]) & scope & ~known
        known |= new
        pending |= new
    return known


def components(rows, scope, complement=False):
    remaining = scope
    parts = []
    while remaining:
        front = remaining & -remaining
        component = front
        remaining ^= front
        while front:
            neighbors = 0
            for i in positions(front):
                neighbors |= ~rows[i] if complement else rows[i]
            front = remaining & neighbors
            component |= front
            remaining ^= front
        parts.append(component)
    return parts


def partition(rows, scope):
    """Maximal proper strong modules of an induced graph of order ≥2."""
    for invert in (False, True):
        result = components(rows, scope, invert)
        if len(result) > 1:
            return result
    # The quotient here is prime. Two vertices share a root child precisely
    # when their minimum common module is proper in scope. A known hull can
    # move its entire bag into the current class in one step.
    remaining = scope
    result = []
    while remaining:
        a = (remaining & -remaining).bit_length() - 1
        bag = 1 << a
        candidates = remaining ^ bag
        while candidates:
            low = candidates & -candidates
            b = low.bit_length() - 1
            candidates ^= low
            hull = pair_hull(rows, scope, a, b)
            if hull != scope:
                bag |= hull
                candidates &= ~hull
        result.append(bag)
        remaining &= ~bag
    return result


def proper_hull(rows):
    """Return a proper non-trivial module, if a pair is contained in one."""
    order = len(rows)
    scope = (1 << order) - 1
    for a in range(order):
        for b in range(a+1, order):
            hull = pair_hull(rows, scope, a, b)
            if hull != scope:
                return hull
    return None
