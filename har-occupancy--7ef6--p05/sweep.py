"""Time spent at each concurrency level for half-open integer intervals."""
from collections import Counter


def occupancy(intervals):
    changes = Counter()
    for start, end in intervals:
        changes[start] += 1
        changes[end] -= 1
    hist = Counter()
    previous = None
    active = 0
    for boundary in sorted(changes):
        if previous is not None:
            hist[active] += boundary - previous
        active += changes[boundary]
        previous = boundary
    return dict(sorted(hist.items()))
