"""Selfridge–Conway on nonnegative rational step densities."""
from fractions import Fraction
from model import PEOPLE


def slices(cake, who, lo, hi):
    for a, b, d in zip(cake.grid, cake.grid[1:], cake.densities[who]):
        left, right = max(a, lo), min(b, hi)
        if left < right:
            yield left, right, d


def mass(cake, who, span):
    return sum(((b - a) * d for a, b, d in slices(cake, who, *span)), Fraction(0))


def mark(cake, who, span, goal):
    if goal == 0:
        return span[0]
    for left, right, density in slices(cake, who, *span):
        volume = density * (right - left)
        if density and goal <= volume:
            return left + goal / density
        goal -= volume
    raise AssertionError("unreachable cut target")


def allocate(cake):
    events, pieces = [], {}
    owned = {p: [] for p in PEOPLE}

    def thirds(who, phase, span):
        lo, hi = span
        goal = mass(cake, who, span) / 3
        if goal:
            cuts = [mark(cake, who, span, i * goal) for i in (1, 2)]
        else:
            cuts = [lo + (hi - lo) * i / 3 for i in (1, 2)]
        boundaries = [lo, *cuts, hi]
        keys = []
        for i, ab in enumerate(zip(boundaries, boundaries[1:]), 1):
            key = phase[0].upper() + str(i)
            pieces[key] = ab
            keys.append(key)
        events.append({"op": "thirds", "phase": phase, "actor": who, "span": list(map(str, span)),
                       "target": str(goal), "cuts": list(map(str, cuts)), "ids": keys[:]})
        return keys

    def take(who, phase, pool, forced=None):
        vals = {k: mass(cake, who, pieces[k]) for k in pool}
        best = [k for k in pool if vals[k] == max(vals.values())]
        if forced is None:
            ranking = cake.ranks[who][phase]
            chosen = min(best, key=lambda k: ranking.index(int(k[1:])))
        else:
            chosen = forced
        rule = "mandatory" if forced is not None else ("remainder" if len(pool) == 1 else "favorite")
        events.append({"op": "take", "phase": phase, "actor": who, "rule": rule,
                       "values": {k: str(v) for k, v in vals.items()}, "maximizers": best, "piece": chosen})
        pool.remove(chosen)
        owned[who].append(chosen)
        return chosen

    pool = thirds("A", "main", (Fraction(0), Fraction(1)))
    vals = {k: mass(cake, "B", pieces[k]) for k in pool}
    leaders = [k for k in pool if vals[k] == max(vals.values())]
    trimmed = None
    goal = cut = tail = None
    if len(leaders) == 1:
        trimmed = leaders[0]
        lo, hi = pieces[trimmed]
        goal = max(v for k, v in vals.items() if k != trimmed)
        cut = mark(cake, "B", (lo, hi), goal)
        pieces[trimmed], tail = (lo, cut), (cut, hi)
    events.append({"op": "trim", "actor": "B", "values": {k: str(v) for k, v in vals.items()},
                   "maximizers": leaders, "piece": trimmed, "target": None if goal is None else str(goal),
                   "cut": None if cut is None else str(cut)})
    first = take("C", "main", pool)
    take("B", "main", pool, trimmed if first != trimmed else None)
    take("A", "main", pool)
    if tail is not None:
        holder, divider = ("C", "B") if first == trimmed else ("B", "C")
        tail_pool = thirds(divider, "tail", tail)
        for who in (holder, "A", divider):
            take(who, "tail", tail_pool)

    allocation = {p: [{"id": k, "span": list(map(str, pieces[k]))} for k in owned[p]] for p in PEOPLE}
    matrix = {p: {q: str(sum(mass(cake, p, pieces[k]) for k in owned[q])) for q in PEOPLE} for p in PEOPLE}
    return {"format": "crumb-parity/1", "profile_sha256": cake.digest(), "events": events,
            "allocation": allocation, "values": matrix}
