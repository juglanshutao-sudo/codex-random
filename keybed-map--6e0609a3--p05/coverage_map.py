"""Build disjoint inclusive rectangles and retain the matching region identities."""
from dataclasses import dataclass
from collections import Counter


@dataclass(frozen=True)
class Zone:
    number: int
    keys: tuple
    velocities: tuple
    certain: bool


def bounded_edges(lo, hi, spans):
    edges = {lo, hi + 1}
    for start, end in spans:
        if start <= hi and end >= lo:
            edges.update((max(lo, start), min(hi, end) + 1))
    ordered = sorted(edges)
    return zip(ordered, ordered[1:])


def signature(active):
    certain = tuple(r.number for r in active if r.certain)
    possible = tuple(r.number for r in active if not r.certain)
    if len(certain) > 1:
        status = "layer"
    elif certain:
        status = "single"
    elif possible:
        status = "conditional"
    else:
        status = "gap"
    return status, certain, possible


def rectangles(zones, keys, velocities):
    """Horizontal velocity runs, then merge adjacent identical runs across keys."""
    finished = []
    previous = {}
    for start, stop in bounded_edges(*keys, (z.keys for z in zones)):
        active = [z for z in zones if z.keys[0] <= start <= z.keys[1]]
        runs = []
        for lower, upper in bounded_edges(*velocities, (z.velocities for z in active)):
            sig = signature([z for z in active if z.velocities[0] <= lower <= z.velocities[1]])
            if runs and runs[-1][2] == sig:
                runs[-1] = (runs[-1][0], upper, sig)
            else:
                runs.append((lower, upper, sig))
        current = {}
        for lower, upper, sig in runs:
            index = lower, upper, sig
            rect = previous.pop(index, None)
            if rect is None:
                status, certain, possible = sig
                rect = dict(keys=[start, stop - 1], velocities=[lower, upper - 1],
                            status=status, definite=list(certain), possible=list(possible))
            else:
                rect["keys"][1] = stop - 1
            current[index] = rect
        finished.extend(previous.values())
        previous = current
    finished.extend(previous.values())
    return sorted(finished, key=lambda r: (r["keys"][0], r["velocities"][0]))


def totals(rects):
    cells = Counter({s: 0 for s in ("gap", "single", "layer", "conditional")})
    for r in rects:
        k, v = r["keys"], r["velocities"]
        cells[r["status"]] += (k[1] - k[0] + 1) * (v[1] - v[0] + 1)
    return dict(cells)
