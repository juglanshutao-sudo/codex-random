"""Exact decimal difference constraints, with checkable paths and cycle certificates."""
from dataclasses import dataclass
from decimal import Decimal

ZERO = Decimal(0)


def decimal_text(value):
    return format(abs(value) if value == 0 else value, 'f')


@dataclass(frozen=True)
class Bound:
    start: str
    end: str
    upper: Decimal
    source: dict

    def record(self):
        return dict(start=self.start, end=self.end, upper_m=decimal_text(self.upper), source=self.source)


def add_interval(bounds, a, b, center, radius, source):
    # x_b - x_a <= center + radius, and x_a - x_b <= radius - center.
    bounds.append(Bound(a, b, center + radius, source))
    bounds.append(Bound(b, a, radius - center, source))


def relax(nodes, bounds, start=None):
    # start=None is equivalent to zero-weight edges from a super-source to all nodes.
    distance = {node: ZERO if start is None or node == start else None for node in nodes}
    predecessor = {}
    changed = None
    for _ in nodes:
        changed = None
        for edge in bounds:
            here = distance[edge.start]
            if here is None:
                continue
            candidate = here + edge.upper
            if distance[edge.end] is None or candidate < distance[edge.end]:
                distance[edge.end] = candidate
                predecessor[edge.end] = edge
                changed = edge.end
        if changed is None:
            break
    return distance, predecessor, changed


def negative_cycle(nodes, predecessor, changed):
    node = changed
    for _ in nodes:
        node = predecessor[node].start
    first = node
    path = []
    while True:
        edge = predecessor[node]
        path.append(edge)
        node = edge.start
        if node == first:
            return list(reversed(path))


def bound_path(predecessor, start, end):
    path = []
    while end != start:
        edge = predecessor[end]
        path.append(edge.record())
        end = edge.start
    return list(reversed(path))


def diagnose_network(table, marks, queries):
    nodes = sorted(table.elevations)
    bounds = []
    for name in nodes:
        if name != table.origin:
            add_interval(bounds, table.origin, name, table.elevations[name], table.step / 2,
                         {"kind": "reference", "datum": name, "source": table.source})
    for mark in marks:
        add_interval(bounds, mark["a"], mark["b"], Decimal(mark["inferred_rise_m"]),
                     Decimal(mark["step_m"]), {"kind": "mark", "mark": mark["mark"],
                                               "line": mark["line"], "source": mark["source"]})
    offsets, pred, changed = relax(nodes, bounds)
    if changed is not None:
        cycle = negative_cycle(nodes, pred, changed)
        total = sum((edge.upper for edge in cycle), ZERO)
        return dict(status="conflict", cycle=[edge.record() for edge in cycle],
                    sum_upper_m=decimal_text(total), gap_m=decimal_text(-total))

    endpoints = sorted({d for pair in queries for d in pair})
    paths = {node: relax(nodes, bounds, node)[:2] for node in endpoints}
    ranges = []
    for a, b in queries:
        highs, forward = paths[a]
        reverse_highs, reverse = paths[b]
        lower, upper = -reverse_highs[a], highs[b]
        nominal = table.pair(a, b)
        ranges.append(dict(start=a, end=b, lower_m=decimal_text(lower), upper_m=decimal_text(upper),
                           nominal_rise_m=decimal_text(nominal), nominal_inside=(lower <= nominal <= upper),
                           upper_path=bound_path(forward, a, b), reverse_upper_path=bound_path(reverse, b, a)))
    return dict(status="feasible", witness_elevations_m={n: decimal_text(offsets[n] - offsets[table.origin]) for n in nodes},
                rise_ranges=ranges)
