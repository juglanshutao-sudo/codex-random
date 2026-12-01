"""Exact affine traffic assignment on small directed networks."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import json


def rational(value, label):
    if isinstance(value, bool) or not isinstance(value, (str, int, F, Decimal)):
        raise ValueError(f"{label} must be an integer, rational or decimal string")
    try:
        return F(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"{label} is not a finite rational number") from exc


@dataclass(frozen=True)
class Edge:
    name: str
    start: str
    end: str
    base: F
    slope: F


def label(mapping, key):
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a nonempty string")
    return value


def read_network(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), parse_float=Decimal)


def unpack(doc):
    if not isinstance(doc, dict):
        raise ValueError("network must be a JSON object")
    source, sink, shortcut = (label(doc, k) for k in ("source", "sink", "shortcut"))
    demand = rational(doc.get("demand"), "demand")
    if demand <= 0 or source == sink:
        raise ValueError("require positive demand and distinct terminals")
    items = doc.get("edges")
    if not isinstance(items, list) or not 1 <= len(items) <= 24:
        raise ValueError("provide 1 to 24 directed edges")
    edges = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("edge must be a JSON object")
        name, start, end = (label(item, k) for k in ("id", "from", "to"))
        base, slope = (rational(item.get(k), k) for k in ("base", "slope"))
        if min(base, slope) < 0 or start == end:
            raise ValueError(f"{name}: require nonnegative coefficients and distinct nodes")
        edges.append(Edge(name, start, end, base, slope))
    names = {edge.name for edge in edges}
    if len(names) != len(edges) or shortcut not in names:
        raise ValueError("require unique edge IDs and an existing shortcut ID")
    return source, sink, demand, shortcut, edges


def paths(edges, source, sink):
    outgoing = {}
    for i, e in enumerate(edges):
        outgoing.setdefault(e.start, []).append((i, e.end))
    found = []

    def walk(node, visited, route):
        if node == sink:
            found.append(route)
            if len(found) > 8:
                raise ValueError("network exceeds the eight-simple-route limit")
            return
        for index, target in outgoing.get(node, []):
            if target not in visited:
                walk(target, visited | {target}, route + (index,))

    walk(source, {source}, ())
    if not found:
        raise ValueError("source and sink disconnected in a compared network")
    return found


def solve_linear(matrix, rhs):
    """Gauss–Jordan elimination, or None for a dependent support."""
    rows = [list(map(F, row)) + [F(value)] for row, value in zip(matrix, rhs)]
    n = len(rows)
    for i in range(n):
        pivot = next((j for j in range(i, n) if rows[j][i]), None)
        if pivot is None:
            return None
        rows[i], rows[pivot] = rows[pivot], rows[i]
        unit = rows[i][i]
        rows[i] = [v / unit for v in rows[i]]
        for j in range(n):
            if j != i and rows[j][i]:
                k = rows[j][i]
                rows[j] = [v - k * w for v, w in zip(rows[j], rows[i])]
    return [row[-1] for row in rows]


def route_cost_terms(routes, edges, factor):
    intercept = [sum(edges[i].base for i in p) for p in routes]
    route_sets = [set(route) for route in routes]
    hessian = [[factor * sum(edges[i].slope for i in p & q) for q in route_sets]
               for p in route_sets]
    return intercept, hessian


def support_matrix(hessian, active):
    rows = [[hessian[i][j] for j in active] + [-1] for i in active]
    return rows + [[1] * len(active) + [0]]


def allocation(routes, edges, demand, factor):
    """Enumerate active route sets. Test global optimality on every route."""
    n = len(routes)
    intercept, hessian = route_cost_terms(routes, edges, factor)
    for size in range(1, n + 1):
        for active in combinations(range(n), size):
            # Hf + b = lambda*1 on used paths; total route flow equals demand.
            matrix = support_matrix(hessian, active)
            result = solve_linear(matrix, [-intercept[i] for i in active] + [demand])
            if result is None or min(result[:-1]) <= 0:
                continue
            flows = [F(0)] * n
            for index, value in zip(active, result[:-1]):
                flows[index] = value
            gradient = [b + sum(v * f for v, f in zip(row, flows))
                        for b, row in zip(intercept, hessian)]
            if min(gradient) == result[-1]:
                return flows, gradient
    raise ArithmeticError("no exact optimality certificate found")


def solve(edges, source, sink, demand):
    routes = paths(edges, source, sink)
    solutions = {}
    for kind, factor in (("wardrop", 1), ("optimal", 2)):
        flows, gradient = allocation(routes, edges, demand, factor)
        link = [sum((f for p, f in zip(routes, flows) if i in p), F(0))
                for i in range(len(edges))]
        times = [e.base + e.slope * x for e, x in zip(edges, link)]
        total = sum(x * t for x, t in zip(link, times))
        cheapest = min(gradient)
        report = []
        for path, flow, cost in zip(routes, flows, gradient):
            report.append(dict(edges=[edges[i].name for i in path], flow=flow,
                               actual_time=sum(times[i] for i in path),
                               decision_cost=cost, gap_to_minimum=cost - cheapest))
        solutions[kind] = dict(total_time=total, mean_time=total / demand, routes=report,
                               edge_flows={e.name: x for e, x in zip(edges, link)},
                               flow_residual=sum(flows) - demand,
                               complementarity_gap=sum(f * (g - cheapest)
                                                       for f, g in zip(flows, gradient)))
    best = solutions["optimal"]["total_time"]
    solutions["price_of_anarchy"] = solutions["wardrop"]["total_time"] / best if best else None
    return solutions


def compare(doc):
    source, sink, demand, shortcut, edges = unpack(doc)
    before = solve([e for e in edges if e.name != shortcut], source, sink, demand)
    after = solve(edges, source, sink, demand)
    change = after["wardrop"]["mean_time"] - before["wardrop"]["mean_time"]
    return dict(demand=demand, shortcut=shortcut, before=before, after=after,
                mean_equilibrium_change=change,
                effect="harm" if change > 0 else "benefit" if change < 0 else "neutral")
