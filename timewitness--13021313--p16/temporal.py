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


def paths(events, arcs, times, origin, reverse=False):
    """Dijkstra on nonnegative reduced weights, converting distances back at the end."""
    from heapq import heappop, heappush

    adjacent = {name: [] for name in events}
    for arc in arcs:
        a, b = arc.start, arc.end
        reduced = arc.weight + times[a] - times[b]
        if reverse:
            a, b = b, a
        adjacent[a].append((b, reduced, arc))
    reached = {origin: 0}
    parents = {}
    heap = [(0, origin)]
    while heap:
        cost, a = heappop(heap)
        if reached[a] != cost:
            continue
        for b, weight, edge in adjacent[a]:
            new = cost + weight
            if b not in reached or new < reached[b]:
                reached[b] = new
                parents[b] = edge
                heappush(heap, (new, b))
    sign = -1 if reverse else 1
    return {v: d + sign * (times[v] - times[origin]) for v, d in reached.items()}, parents


def solve(network):
    events, origin = network["events"], network["origin"]
    arcs = arcs_for(network["constraints"])
    times, cycle = feasible_or_cycle(events, arcs)
    if cycle:
        return {"status": "infeasible", "cycle": [asdict(edge) for edge in cycle],
                "sum": sum(edge.weight for edge in cycle)}
    upper, _ = paths(events, arcs, times, origin)
    back, _ = paths(events, arcs, times, origin, reverse=True)
    windows = {v: {"min": -back[v] if v in back else None, "max": upper.get(v)}
               for v in events}
    return {"status": "feasible", "origin": origin,
            "schedule": {v: times[v] - times[origin] for v in events},
            "windows": windows}


def explain(network, target, side):
    events, origin = network["events"], network["origin"]
    arcs = arcs_for(network["constraints"])
    times, cycle = feasible_or_cycle(events, arcs)
    if cycle:
        return {"status": "infeasible", "cycle": [asdict(edge) for edge in cycle],
                "sum": sum(edge.weight for edge in cycle)}
    reverse = side == "min"
    costs, parents = paths(events, arcs, times, origin, reverse)
    report = {"status": "bound", "origin": origin, "event": target, "side": side,
              "schedule": {v: times[v] - times[origin] for v in events}}
    if target not in costs:
        return dict(report, value=None, cut=sorted(costs))
    value = -costs[target] if reverse else costs[target]
    path = []
    here = target
    while here != origin:
        arc = parents[here]
        path.append(arc)
        here = arc.end if reverse else arc.start
    if not reverse:
        path.reverse()
    # Cap the reduced distances at the target distance. These capped values
    # still satisfy every reduced triangle inequality, including arcs whose
    # source is unreachable. Undo reweighting to attain the endpoint exactly.
    sign = -1 if reverse else 1
    reduced = {v: d - sign * (times[v] - times[origin]) for v, d in costs.items()}
    cap = reduced[target]
    for event in events:
        report["schedule"][event] += sign * min(reduced.get(event, cap), cap)
    return dict(report, value=value, path=[asdict(edge) for edge in path], sum=costs[target])
