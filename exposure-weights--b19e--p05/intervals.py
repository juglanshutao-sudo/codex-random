"""Intervals are half-open. All time arithmetic is in decimal seconds."""
from bisect import bisect_right
from decimal import Decimal

ZERO = Decimal(0)

class Coverage:
    """Union of GTIs with a prefix integral for arbitrary, unordered query bins."""

    def __init__(self, intervals):
        self.raw_count = len(intervals)
        merged = []
        for start, stop in sorted(intervals):
            if stop < start:
                raise ValueError("A GTI ends before it starts.")
            if stop == start:
                continue
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], stop))
            else:
                merged.append((start, stop))
        self.intervals = merged
        self.starts = [a for a, _ in merged]
        self.prefix = [ZERO]
        for a, b in merged:
            self.prefix.append(self.prefix[-1] + b - a)

    def integral(self, t):
        i = bisect_right(self.starts, t) - 1
        if i < 0:
            return ZERO
        start, stop = self.intervals[i]
        return self.prefix[i] + min(t, stop) - start

    def seconds(self, start, stop):
        if stop <= start:
            raise ValueError("Each observation bin must have positive duration.")
        return self.integral(stop) - self.integral(start)

    def gaps(self, start, stop):
        """Report uncovered spans in a bin; skip earlier GTIs via the same index."""
        if stop <= start:
            raise ValueError("Each observation bin must have positive duration.")
        cursor = start
        i = max(0, bisect_right(self.starts, start) - 1)
        while i < len(self.intervals):
            a, b = self.intervals[i]
            if a >= stop:
                break
            if cursor < a:
                yield cursor, min(a, stop)
            cursor = max(cursor, b)
            if cursor >= stop:
                return
            i += 1
        if cursor < stop:
            yield cursor, stop
