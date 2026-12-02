"""Exact circular arithmetic on rational day stamps; plotting uses floats only."""
from dataclasses import dataclass
from fractions import Fraction


def fold(time, epoch, period):
    if period <= 0:
        raise ValueError("period must be positive")
    cycle, remainder = divmod(time - epoch, period)
    return cycle, remainder / period


@dataclass(frozen=True)
class Arc:
    start: Fraction
    end: Fraction
    width: Fraction

    @property
    def wraps(self):
        return self.end <= self.start


def largest_arcs(phases):
    points = sorted(set(phases))
    if not points:
        return []
    if points[0] < 0 or points[-1] >= 1:
        raise ValueError("phases must be in [0,1)")
    successors = points[1:] + [points[0] + 1]
    arcs = [Arc(a, b % 1, b-a) for a, b in zip(points, successors)]
    widest = max(arc.width for arc in arcs)
    return [arc for arc in arcs if arc.width == widest]


def next_window(arc, epoch, period, after):
    """First non-expired occurrence. Keep full endpoints and clip available start."""
    t0 = epoch + arc.start * period
    t1 = t0 + arc.width * period
    cycle = (after - t1) // period + 1
    start = t0 + cycle * period
    end = t1 + cycle * period
    return start, max(start, after), end
