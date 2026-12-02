"""Bit masks use a single shared, lexicographically sorted leaf index."""


def canonical(side, universe):
    """Prefer the smaller side; on a tie prefer the side with the first leaf."""
    other = universe ^ side
    if side.bit_count() == other.bit_count():
        return side if side & 1 else other
    return side if side.bit_count() < other.bit_count() else other


def crossing(left, right, universe):
    """Give one leaf index per intersection or None when splits can coexist."""
    cells = (left & right, left & ~right, right & ~left, universe & ~(left | right))
    if all(cells):
        return tuple((cell & -cell).bit_length() - 1 for cell in cells)
    return None


def span(mask):
    """Return the inclusive bounds of set bits in a nonempty split side."""
    return (mask & -mask).bit_length() - 1, mask.bit_length() - 1


class IntervalIndex:
    """Intervals crossing a median are stored here; the other two groups recurse."""

    def __init__(self, intervals):
        middles = sorted((lo + hi) // 2 for lo, hi, _ in intervals)
        self.center = middles[len(middles) // 2]
        lower, higher, across = [], [], []
        for interval in intervals:
            lo, hi, _ = interval
            if hi < self.center:
                lower.append(interval)
            elif lo > self.center:
                higher.append(interval)
            else:
                across.append(interval)
        self.by_start = sorted(across)
        self.by_end = sorted(across, key=lambda x: x[1], reverse=True)
        self.lower = IntervalIndex(lower) if lower else None
        self.higher = IntervalIndex(higher) if higher else None

    def intersecting(self, first, last):
        if last < self.center:
            for lo, _, mask in self.by_start:
                if lo > last:
                    break
                yield mask
        elif first > self.center:
            for _, hi, mask in self.by_end:
                if hi < first:
                    break
                yield mask
        else:
            for _, _, mask in self.by_start:
                yield mask
        if self.lower is not None and first < self.center:
            yield from self.lower.intersecting(first, last)
        if self.higher is not None and last > self.center:
            yield from self.higher.intersecting(first, last)


def candidate_pairs(left_only, right_only):
    """Keep the original mask order for reproducible witness sampling."""
    if len(left_only) * len(right_only) <= 64:
        for left in left_only:
            for right in right_only:
                yield left, right
        return
    index = IntervalIndex([(*span(mask), mask) for mask in right_only])
    for left in left_only:
        # Disjoint spans imply disjoint sides. Overlap still requires the exact test.
        for right in sorted(index.intersecting(*span(left))):
            yield left, right
