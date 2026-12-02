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


def _arcs(phases):
    points = sorted(set(phases))
    if not points:
        return []
    if points[0] < 0 or points[-1] >= 1:
        raise ValueError("phases must be in [0,1)")
    successors = points[1:] + [points[0] + 1]
    return [Arc(a, b % 1, b-a) for a, b in zip(points, successors)]


def largest_arcs(phases):
    arcs = _arcs(phases)
    if not arcs:
        return []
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

def one_more(phases):
    """Bisect a widest gap. Every other gap remains an independent lower bound."""
    arcs = sorted(_arcs(phases), key=lambda arc: -arc.width)
    if not arcs:
        return []
    widest = arcs[0].width
    remaining = max(widest / 2, arcs[1].width if len(arcs) > 1 else 0)
    return [((arc.start + widest / 2) % 1, remaining)
            for arc in arcs if arc.width == widest]
