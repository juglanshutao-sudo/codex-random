"""Exact target-period retiming for small single-clock graphs."""
import argparse
from collections import deque
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import sys


class InputError(ValueError):
    def __init__(self, message, **details):
        super().__init__(message)
        self.details = details


SCALE = 10**6


def ticks(value, field):
    if type(value) not in (int, str, Decimal):
        raise InputError(f"{field} must be a positive decimal")
    try:
        number = Decimal(value)
    except (InvalidOperation, ValueError):
        raise InputError(f"{field} must be a positive decimal") from None
    if not number.is_finite() or not Decimal("0.000001") <= number <= 10**12:
        raise InputError(f"{field} must be between 0.000001 and 1e12")
    p, q = number.as_integer_ratio()
    count, remainder = divmod(p * SCALE, q)
    if remainder:
        raise InputError(f"{field} supports at most six fractional places")
    return count


def amount(count):
    integer, fraction = divmod(count, SCALE)
    return f"{integer}.{fraction:06d}".rstrip("0") if fraction else integer


def distinct_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


@dataclass(frozen=True)
class Edge:
    id: str
    u: str
    v: str
    w: int


def fields(obj, names, where):
    if not isinstance(obj, dict) or set(obj) != set(names):
        raise InputError(f"{where} requires fields {', '.join(names)}")


def parse(model):
    fields(model, ["vertices", "edges", "target"], "model")
    vertices = model["vertices"]
    if not isinstance(vertices, dict) or not 1 <= len(vertices) <= 100:
        raise InputError("vertices must name 1 to 100 operations")
    if any(not isinstance(k, str) or not k.strip() for k in vertices):
        raise InputError("vertex names must be nonempty strings")
    delays = {k: ticks(v, f"delay[{k}]") for k, v in vertices.items()}
    raw = model["edges"]
    if not isinstance(raw, list) or len(raw) > 5000:
        raise InputError("edges must be an array of at most 5000 wires")
    edges, ids = [], set()
    for index, item in enumerate(raw):
        fields(item, ["id", "from", "to", "registers"], f"edge[{index}]")
        key, u, v, w = (item[k] for k in ("id", "from", "to", "registers"))
        if not isinstance(key, str) or not key.strip() or key in ids:
            raise InputError(f"edge[{index}] requires a unique nonempty string id")
        if not all(isinstance(x, str) and x in delays for x in (u, v)):
            raise InputError(f"unknown endpoint on edge {key}")
        if type(w) is not int or w < 0:
            raise InputError(f"registers on edge {key} must be a nonnegative integer")
        ids.add(key)
        edges.append(Edge(key, u, v, w))
    return delays, edges, ticks(model["target"], "target")


def critical(delays, edges):
    outgoing = {v: [] for v in delays}
    incoming = {v: [] for v in delays}
    for e in edges:
        if e.w == 0:
            outgoing[e.u].append(e)
            incoming[e.v].append(e)
    indegree = {v: len(es) for v, es in incoming.items()}
    ready = deque(v for v in delays if not indegree[v])
    arrival, pred = dict(delays), {}
    while ready:
        u = ready.popleft()
        for e in outgoing[u]:
            t = arrival[u] + delays[e.v]
            if t > arrival[e.v]:
                arrival[e.v], pred[e.v] = t, e
            indegree[e.v] -= 1
            if not indegree[e.v]:
                ready.append(e.v)
    remaining = {v for v in delays if indegree[v]}
    if remaining:
        v = next(v for v in delays if v in remaining)
        trail, positions = [], {}
        while v not in positions:
            positions[v] = len(trail)
            e = next(e for e in incoming[v] if e.u in remaining)
            trail.append(e.id)
            v = e.u
        raise InputError("zero-register cycle", cycle_edges=trail[positions[v]:][::-1])
    end = max(delays, key=arrival.get)
    v, path = end, []
    while v in pred:
        e = pred[v]
        path.append(e.id)
        v = e.u
    return {"delay": amount(arrival[end]), "from": v, "to": end, "edges": path[::-1]}


def path_tables(delays, edges):
    # Cost excludes the starting vertex, so concatenating two paths adds costs.
    cost = {(v, v): (0, 0) for v in delays}
    first = {}
    for e in edges:
        key, candidate = (e.u, e.v), (e.w, -delays[e.v])
        if key not in cost or candidate < cost[key]:
            cost[key], first[key] = candidate, e
    for k in delays:
        for u in delays:
            left = cost.get((u, k))
            if left is None:
                continue
            for v in delays:
                right = cost.get((k, v))
                if right is None:
                    continue
                candidate = (left[0] + right[0], left[1] + right[1])
                if (u, v) not in cost or candidate < cost[u, v]:
                    cost[u, v] = candidate
                    first[u, v] = first[u, k]
    return cost, first


@dataclass(frozen=True)
class Bound:
    # r[dst] - r[src] <= limit
    src: str
    dst: str
    limit: int
    reason: dict


def all_bounds(delays, edges, target, cost):
    bounds = [Bound(e.v, e.u, e.w, {"kind": "edge", "id": e.id}) for e in edges]
    for (u, v), (w, negative_delay) in cost.items():
        duration = delays[u] - negative_delay
        if duration > target:
            bounds.append(Bound(v, u, w - 1, {"kind": "timing", "W": w, "D": amount(duration)}))
    return bounds


def potentials(nodes, bounds):
    # Initial zero distances simulate a supersource reaching every component.
    dist = dict.fromkeys(nodes, 0)
    pred = {}
    for _ in nodes:
        changed = None
        for b in bounds:
            candidate = dist[b.src] + b.limit
            if dist[b.dst] > candidate:
                dist[b.dst], pred[b.dst], changed = candidate, b, b.dst
        if changed is None:
            base = dist[next(iter(nodes))]
            return {v: t - base for v, t in dist.items()}, []
    v = changed
    for _ in nodes:
        v = pred[v].src
    start, cycle = v, []
    while True:
        b = pred[v]
        cycle.append(b)
        v = b.src
        if v == start:
            return None, cycle[::-1]


def describe(b, first):
    reason = dict(b.reason)
    if reason["kind"] == "timing":
        u = b.dst
        path = []
        while u != b.src:
            e = first[u, b.src]
            path.append(e.id)
            u = e.v
        reason["path"] = path
    return {"from": b.src, "to": b.dst, "bound": b.limit, "reason": reason}


def target_report(delays, edges, target, before, cost, first):
    bounds = all_bounds(delays, edges, target, cost)
    r, cycle = potentials(delays, bounds)
    result = {"target": amount(target), "before": before}
    if cycle:
        return dict(result, status="infeasible", witness={
            "sum": sum(b.limit for b in cycle), "cycle": [describe(b, first) for b in cycle]})
    retimed = [Edge(e.id, e.u, e.v, e.w + r[e.v] - r[e.u]) for e in edges]
    return dict(result, status="feasible", potentials=r, after=critical(delays, retimed),
                edges=[{"id": e.id, "from": e.u, "to": e.v, "before": e.w, "after": f.w}
                       for e, f in zip(edges, retimed)])


def solve(model, optimal=False):
    delays, edges, target = parse(model)
    before = critical(delays, edges)
    cost, first = path_tables(delays, edges)
    if not optimal:
        return target_report(delays, edges, target, before, cost, first)

    # Every attainable critical period is a D entry. Feasibility is monotone.
    candidates = sorted({delays[u] - negative for (u, _), (_, negative) in cost.items()})
    lo, hi = 0, len(candidates) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        bounds = all_bounds(delays, edges, candidates[mid], cost)
        _, cycle = potentials(delays, bounds)
        if cycle:
            lo = mid + 1
        else:
            hi = mid
    best = candidates[lo]
    # All path weights are integer ticks, so excluding best-1 excludes every
    # smaller attainable period. This also covers a one-tick single vertex.
    return {"status": "optimal", "minimum_period": amount(best),
            "attainment": target_report(delays, edges, best, before, cost, first),
            "lower": target_report(delays, edges, best - 1, before, cost, first)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON circuit file, or - for stdin")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--optimal", action="store_true", help="find and certify the minimum period")
    mode.add_argument("--target", help="override the requested clock period")
    args = parser.parse_args()
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf8")
        model = json.loads(raw, object_pairs_hook=distinct_keys, parse_float=Decimal)
        if args.target is not None:
            if not isinstance(model, dict):
                raise InputError("model must be an object")
            model["target"] = args.target
        result = solve(model, optimal=args.optimal)
    except (ValueError, OSError, RecursionError) as exc:
        print(json.dumps({"status": "invalid", "message": str(exc), **getattr(exc, "details", {})}))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
