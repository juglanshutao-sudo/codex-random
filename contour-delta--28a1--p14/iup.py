"""Closed contours in point-number order. All interpolation uses rational arithmetic."""
from bisect import bisect_left
from dataclasses import dataclass
from fractions import Fraction


def axis(x, a, b, da, db):
    if a == b:
        if da == db:
            return da, 'same_coord_same_delta'
        return 0, 'same_coord_conflict'
    if a > b:
        a, b, da, db = b, a, db, da
    if x <= a:
        return da, 'clamp_low'
    if x >= b:
        return db, 'clamp_high'
    return da + Fraction((db - da) * (x - a), b - a), 'interpolate'


def between(coords, deltas, point, left, right):
    return [axis(coords[point][k], coords[left][k], coords[right][k],
                 deltas[left][k], deltas[right][k]) for k in range(2)]


def infer(coords, deltas):
    anchors = [i for i, d in enumerate(deltas) if d is not None]
    trace = []
    for i, delta in enumerate(deltas):
        if delta is not None:
            neighbors, rules = (i, i), ('explicit',) * 2
        elif not anchors:
            neighbors, delta, rules = (), (0, 0), ('no_anchor',) * 2
        elif len(anchors) == 1:
            neighbors = (anchors[0], anchors[0])
            delta, rules = deltas[anchors[0]], ('single_anchor',) * 2
        else:
            pos = bisect_left(anchors, i)
            neighbors = (anchors[pos-1], anchors[pos % len(anchors)])
            delta, rules = zip(*between(coords, deltas, i, *neighbors))
        trace.append(dict(point=i, coord=coords[i], delta=tuple(delta), neighbors=neighbors, rules=rules))
    return trace


def distance2(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


@dataclass(frozen=True)
class Paths:
    """Min-length paths, their count, a witness, and vertices common to all."""
    example: tuple
    count: int
    common: int

    def append(self, vertex):
        return Paths(self.example + (vertex,), self.count, self.common | (1 << vertex))


def merge(best, candidate):
    if best is None or len(candidate.example) < len(best.example):
        return candidate
    if len(candidate.example) == len(best.example):
        return Paths(min(best.example, candidate.example), best.count + candidate.count,
                     best.common & candidate.common)
    return best


def result(paths, n):
    if paths is None:
        return None
    return dict(anchors=list(paths.example), solutions=paths.count,
                mandatory=[i for i in range(n) if paths.common & (1 << i)])


def optimize(coords, target, tolerance, allowed=None):
    """Use original target deltas at retained anchors. Distances are Euclidean."""
    n = len(coords)
    choices = sorted(range(n) if allowed is None else allowed)
    budget = tolerance ** 2
    if all(distance2(d, (0, 0)) <= budget for d in target):
        return result(Paths((), 1, 0), n)
    best = None
    for i in choices:
        if all(distance2(d, target[i]) <= budget for d in target):
            best = merge(best, Paths((i,), 1, 1 << i))
    if best is not None:
        return result(best, n)

    # Directed feasibility includes the arc across the index seam when b < a.
    arcs = set()
    for a in choices:
        for b in choices:
            if a == b:
                continue
            for step in range(1, (b - a) % n):
                i = (a + step) % n
                estimated = tuple(v for v, _ in between(coords, target, i, a, b))
                if distance2(estimated, target[i]) > budget:
                    break
            else:
                arcs.add((a, b))

    # Enumerate the smallest retained index: each cyclic set has one owner.
    for offset, start in enumerate(choices):
        paths = {start: Paths((start,), 1, 1 << start)}
        for end in choices[offset + 1:]:
            shortest = None
            for prev, path in paths.items():
                if (prev, end) in arcs:
                    shortest = merge(shortest, path.append(end))
            if shortest is not None:
                paths[end] = shortest
                if (end, start) in arcs:
                    best = merge(best, shortest)
    return result(best, n)
