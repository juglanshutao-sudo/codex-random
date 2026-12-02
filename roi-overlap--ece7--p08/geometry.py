"""Pixel-center scan conversion. A span covers integer columns [start, stop)."""
from collections import defaultdict
from fractions import Fraction
from math import ceil, floor


def row_spans(points, y, width, sampling="center"):
    """Intersect a closed polygon with row y+1/2; apply the even-odd rule."""
    crossings = []
    center = Fraction(2 * y + 1, 2)
    a = points[-1]
    for b in points:
        (x0, y0), (x1, y1) = a, b
        if min(y0, y1) <= center < max(y0, y1):
            crossings.append(x0 + (center - y0) * (x1 - x0) / (y1 - y0))
        a = b
    crossings.sort()
    half = Fraction(1, 2)
    for left, right in zip(crossings[::2], crossings[1::2]):
        if sampling == "imagej":
            lo, hi = floor(left + half), floor(right + half)
        else:
            lo, hi = ceil(left - half), ceil(right - half)
        lo, hi = max(0, lo), min(width, hi)
        if lo < hi:
            yield lo, hi


def membership_runs(spans, width):
    """Sweep tagged intervals. Handle coincident starts and ends as one event."""
    events = defaultdict(list)
    for source_id, lo, hi in spans:
        events[lo].append((source_id, 1))
        events[hi].append((source_id, -1))
    active = {}
    previous = 0
    for x, changes in sorted(events.items()):
        if previous < x:
            yield previous, x, tuple(sorted(active))
        for source_id, delta in changes:
            count = active.get(source_id, 0) + delta
            if count:
                active[source_id] = count
            else:
                active.pop(source_id, None)
        previous = x
    if previous < width:
        yield previous, width, tuple(sorted(active))
