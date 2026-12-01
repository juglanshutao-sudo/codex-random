"""Query silence boundaries on one unfolded performance timeline."""
from bisect import bisect_right


class SilenceIndex:
    def __init__(self, notes, end):
        merged = []
        for start, stop in sorted(notes):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], stop)
            else:
                merged.append([start, stop])
        self.starts = [a for a, _ in merged]
        self.ends = [b for _, b in merged]
        self.end = end

    def around(self, boundary):
        pos = bisect_right(self.starts, boundary)
        if pos and self.starts[pos-1] < boundary < self.ends[pos-1]:
            return boundary, boundary
        if pos and self.starts[pos-1] == boundary:
            previous = self.ends[pos-2] if pos > 1 else 0
            return previous, boundary
        previous = self.ends[pos-1] if pos else 0
        upcoming = self.starts[pos] if pos < len(self.starts) else self.end
        return previous, upcoming
