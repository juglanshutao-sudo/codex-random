"""Exact-integer simple temporal network solver."""
from dataclasses import dataclass, asdict


@dataclass(frozen=True, order=True)
class Arc:
    label: str
    side: str
    start: str
    end: str
    weight: int


def arcs_for(rows):
    arcs = []
    for row in rows:
        a, b = row["from"], row["to"]
        if row["min"] is not None:
            arcs.append(Arc(row["id"], "min", b, a, -row["min"]))
        if row["max"] is not None:
            arcs.append(Arc(row["id"], "max", a, b, row["max"]))
    return sorted(arcs)


def feasible_or_cycle(events, arcs):
    # A virtual zero-weight source reaches *every* component.
    times = dict.fromkeys(events, 0)
    previous = {}
    for _ in events:
        changed = None
        for edge in arcs:
            candidate = times[edge.start] + edge.weight
            if candidate < times[edge.end]:
                times[edge.end] = candidate
                previous[edge.end] = edge
                changed = edge.end
        if changed is None:
            return times, []
    # Follow predecessors past the transient tail, then recover the cycle.
    for _ in events:
        changed = previous[changed].start
    closing = changed
    backward = []
    while True:
        edge = previous[changed]
        backward.append(edge)
        changed = edge.start
        if changed == closing:
            break
    cycle = list(reversed(backward))
    first = cycle.index(min(cycle))
    return None, cycle[first:] + cycle[:first]


def distances(events, arcs, times, origin, reverse=False):
    """Dijkstra on nonnegative reduced weights, converting distances back at the end."""
    from heapq import heappop, heappush

    adjacent = {name: [] for name in events}
    for arc in arcs:
        a, b = arc.start, arc.end
        reduced = arc.weight + times[a] - times[b]
        if reverse:
            a, b = b, a
        adjacent[a].append((b, reduced))
    reached = {origin: 0}
    heap = [(0, origin)]
    while heap:
        cost, a = heappop(heap)
        if reached[a] != cost:
            continue
        for b, weight in adjacent[a]:
            new = cost + weight
            if b not in reached or new < reached[b]:
                reached[b] = new
                heappush(heap, (new, b))
    sign = -1 if reverse else 1
    return {v: d + sign * (times[v] - times[origin]) for v, d in reached.items()}


def solve(network):
    events, origin = network["events"], network["origin"]
    arcs = arcs_for(network["constraints"])
    times, cycle = feasible_or_cycle(events, arcs)
    if cycle:
        return {"status": "infeasible", "cycle": [asdict(edge) for edge in cycle],
                "sum": sum(edge.weight for edge in cycle)}
    upper = distances(events, arcs, times, origin)
    back = distances(events, arcs, times, origin, reverse=True)
    windows = {v: {"min": -back[v] if v in back else None, "max": upper.get(v)}
               for v in events}
    return {"status": "feasible", "origin": origin,
            "schedule": {v: times[v] - times[origin] for v in events},
            "windows": windows}
