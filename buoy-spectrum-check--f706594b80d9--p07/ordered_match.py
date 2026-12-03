"""Maximum coverage, minimum lag chronological pairing on sorted timestamps."""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from fractions import Fraction


@dataclass(frozen=True)
class Chain:
    count: int
    cost: int
    last: int
    ambiguous: bool


def best(left, right):
    """Merge disjoint groups of nonempty chains, breaking ties by last edge."""
    if left is None:
        return right
    if right is None:
        return left
    a, b = (left.count, -left.cost), (right.count, -right.cost)
    if a != b:
        return left if a > b else right
    return Chain(left.count, left.cost, min(left.last, right.last), True)


def optimal_pairs(spectra, bulk, tolerance):
    """Return index pairs, total lag, and whether several optimal pair sets exist.

    Inputs are strictly increasing integer timestamps in the same unit. Every
    path ends at one eligible edge (spectrum index, bulk index). A Fenwick tree
    queries the optimum among paths ending strictly before each bulk index.
    """
    if tolerance < 0 or any(a >= b for seq in (spectra, bulk) for a, b in zip(seq, seq[1:])):
        raise ValueError("expected increasing unique time keys and nonnegative tolerance")
    prefixes = [None] * (len(bulk) + 1)
    parent_edges = [None]

    def prefix(length):
        chosen = None
        while length:
            chosen = best(chosen, prefixes[length])
            length -= length & -length
        return chosen or Chain(0, 0, 0, False)

    for i, t in enumerate(spectra):
        lo = bisect_left(bulk, t - tolerance)
        hi = bisect_right(bulk, t + tolerance)
        updates = []
        for j in range(lo, hi):
            previous = prefix(j)
            node = len(parent_edges)
            parent_edges.append((i, j, previous.last))
            chain = Chain(previous.count + 1, previous.cost + abs(t - bulk[j]), node, previous.ambiguous)
            updates.append((j + 1, chain))
        # All candidates for one spectrum must see only earlier spectra.
        for end, chain in updates:
            while end <= len(bulk):
                prefixes[end] = best(prefixes[end], chain)
                end += end & -end

    winner = prefix(len(bulk))
    node = winner.last
    path = []
    while node:
        i, j, node = parent_edges[node]
        path.append((i,j))
    return path[::-1], winner.cost, winner.ambiguous


EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
MICROSECOND = timedelta(microseconds=1)


def station_assignments(observations, times, tolerance_s):
    """Optimize each station independently using exact integer microseconds."""
    spectra = {}
    for station, dt in sorted(observations):
        spectra.setdefault(station, []).append(dt)
    assignments, diagnostics = {}, {}
    window = int(Fraction(str(tolerance_s)) * 1_000_000)
    for station, instants in spectra.items():
        standards = times.get(station, [])
        wave_us = [(t - EPOCH) // MICROSECOND for t in instants]
        bulk_us = [(t - EPOCH) // MICROSECOND for t in standards]
        pairs, cost_us, ambiguous = optimal_pairs(wave_us, bulk_us, window)
        for i, j in pairs:
            assignments[station, instants[i]] = standards[j]
        diagnostics[station] = {"matched": len(pairs), "total_absolute_offset_s": cost_us / 1_000_000,
                                "multiple_optimal_pair_sets": ambiguous}
    return assignments, diagnostics
