"""Exact DC terminal measurements on an undirected resistor multigraph."""
from dataclasses import dataclass
from fractions import Fraction
from heapq import heappop, heappush
import re


@dataclass(frozen=True)
class Edge:
    name: str
    u: str
    v: str
    r: Fraction


@dataclass(frozen=True)
class Circuit:
    nodes: tuple
    edges: tuple
    source: str
    sink: str


def parse_circuit(data):
    if not isinstance(data, dict):
        raise ValueError("a circuit must be an object")
    nodes = data.get("nodes")
    if not isinstance(nodes, list) or not 2 <= len(nodes) <= 32:
        raise ValueError("nodes must list 2 to 32 names")
    if any(not isinstance(v, str) or not v.strip() for v in nodes) or len(nodes) != len(set(nodes)):
        raise ValueError("node names must be nonempty, unique strings")
    s, t = data.get("source"), data.get("sink")
    if s not in nodes or t not in nodes or s == t:
        raise ValueError("source and sink must name distinct declared nodes")
    items = data.get("edges")
    if not isinstance(items, list) or len(items) > 96:
        raise ValueError("edges must list at most 96 resistors")
    edges = []
    seen = set()
    for row in items:
        if not isinstance(row, list) or len(row) != 4:
            raise ValueError("each edge must be [id, u, v, resistance_ohm]")
        name, u, v, raw = row
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError("edge IDs must be nonempty, unique strings")
        if u not in nodes or v not in nodes or u == v:
            raise ValueError(f"{name}: endpoints must name distinct declared nodes")
        if type(raw) not in (int, str) or len(str(raw)) > 32:
            raise ValueError(f"{name}: use a positive integer or a short rational string")
        if not re.fullmatch(r"[0-9]+(?:/[0-9]+|\.[0-9]+)?", str(raw)):
            raise ValueError(f"{name}: use integer, a/b or decimal notation")
        try:
            r = Fraction(raw)
        except (ValueError, ZeroDivisionError):
            raise ValueError(f"{name}: invalid resistance") from None
        if r <= 0 or r.numerator.bit_length() > 100 or r.denominator.bit_length() > 100:
            raise ValueError(f"{name}: require positive numerator and denominator of at most 100 bits")
        seen.add(name)
        edges.append(Edge(name, u, v, r))
    return Circuit(tuple(nodes), tuple(edges), s, t)


def reachable_paths(circuit, edges):
    """One shortest path and the full source component, retaining parallel edge IDs."""
    adjacent = {node: [] for node in circuit.nodes}
    for e in edges:
        adjacent[e.u].append((e.v, e))
        adjacent[e.v].append((e.u, e))
    queue = [(Fraction(0), circuit.source)]
    dist = {circuit.source: Fraction(0)}
    previous = {}
    while queue:
        length, u = heappop(queue)
        if length != dist[u]:
            continue
        for v, e in adjacent[u]:
            alt = length + e.r
            if v not in dist or alt < dist[v]:
                dist[v] = alt
                previous[v] = (u, e.name)
                heappush(queue, (alt, v))
    path = []
    if circuit.sink in dist:
        node = circuit.sink
        while node != circuit.source:
            node, name = previous[node]
            path.append(name)
    return dist, path[::-1]


def linear_solve(a, b):
    """Rational elimination. Leading minors of a grounded connected Laplacian are positive."""
    n = len(b)
    for k in range(n):
        for i in range(k + 1, n):
            if not a[i][k]:
                continue
            ratio = a[i][k] / a[k][k]
            for j in range(k + 1, n):
                a[i][j] -= ratio * a[k][j]
            b[i] -= ratio * b[k]
    x = [Fraction(0)] * n
    for i in reversed(range(n)):
        x[i] = (b[i] - sum(a[i][j] * x[j] for j in range(i + 1, n))) / a[i][i]
    return x


def measure(circuit, skip=None):
    edges = [e for e in circuit.edges if e.name != skip]
    dist, path = reachable_paths(circuit, edges)
    if circuit.sink not in dist:
        return {"status": "open", "effective_ohm": None, "shortest_ohm": None, "path": [],
                "relative_bias": None, "voltage_V": {}, "current_A": {}, "max_kcl_A": None,
                "dissipated_W": None, "power_error_W": None}
    unknowns = [u for u in circuit.nodes if u in dist and u != circuit.sink]
    index = {node: i for i, node in enumerate(unknowns)}
    a = [[Fraction(0) for _ in unknowns] for _ in unknowns]
    b = [Fraction(int(node == circuit.source)) for node in unknowns]
    for e in edges:
        g = 1 / e.r
        for u, v in ((e.u, e.v), (e.v, e.u)):
            if u in index:
                i = index[u]
                a[i][i] += g
                if v in index:
                    a[i][index[v]] -= g
    voltages = dict(zip(unknowns, linear_solve(a, b)))
    voltages[circuit.sink] = Fraction(0)
    currents = {}
    net = {node: Fraction(0) for node in circuit.nodes}
    power = Fraction(0)
    for e in edges:
        current = (voltages[e.u] - voltages[e.v]) / e.r if e.u in dist else Fraction(0)
        currents[e.name] = current
        net[e.u] += current
        net[e.v] -= current
        power += current * current * e.r
    net[circuit.source] -= 1
    net[circuit.sink] += 1
    effective = voltages[circuit.source]
    shortest = dist[circuit.sink]
    return {"status": "connected", "effective_ohm": effective, "shortest_ohm": shortest,
            "relative_bias": (shortest - effective) / effective, "path": path,
            "voltage_V": {u: voltages.get(u) for u in circuit.nodes}, "current_A": currents,
            "max_kcl_A": max(map(abs, net.values())), "dissipated_W": power,
            "power_error_W": abs(power - effective)}


def deletions(circuit, base):
    result = []
    for e in circuit.edges:
        after = measure(circuit, skip=e.name)
        delta = None
        if base["status"] == after["status"] == "connected":
            delta = after["effective_ohm"] - base["effective_ohm"]
        if base["status"] == "open":
            outcome = "already_open"
        elif after["status"] == "open":
            outcome = "new_open"
        elif delta == 0:
            outcome = "unchanged"
        else:
            outcome = "increased"
        result.append({"edge": e.name, "before_status": base["status"], "outcome": outcome,
                       "after_status": after["status"],
                       "after_ohm": after["effective_ohm"], "delta_ohm": delta})
    return result


def predict_deletions(circuit, base):
    """Predict outages using only the intact network's port currents and endpoint resistances."""
    pair_resistance = {}
    predictions = []
    for e in circuit.edges:
        current = base["current_A"].get(e.name)
        endpoint_r = leverage = denominator = bypass_r = delta = None
        kind = "already_open"
        outcome = "already_open"
        if current is not None:
            pair = tuple(sorted((e.u, e.v)))
            if pair not in pair_resistance:
                # Measure the original graph with different external terminals; keep e in place.
                if set(pair) == {circuit.source, circuit.sink}:
                    pair_resistance[pair] = base["effective_ohm"]
                else:
                    local = Circuit(circuit.nodes, circuit.edges, *pair)
                    pair_resistance[pair] = measure(local)["effective_ohm"]
            endpoint_r = pair_resistance[pair]
            leverage = endpoint_r / e.r
            denominator = 1 - leverage
            if denominator:
                bypass_r = endpoint_r / denominator
                delta = current**2 * e.r / denominator
                kind = "finite_reroute"
                outcome = "increased" if delta else "unchanged"
            elif current:
                kind = "terminal_bridge"
                outcome = "new_open"
            else:
                kind = "unloaded_bridge"
                outcome = "unchanged"
                delta = Fraction(0)
        predictions.append({"edge": e.name, "edge_ohm": e.r, "current_A": current,
                            "endpoint_ohm": endpoint_r, "leverage": leverage,
                            "denominator": denominator, "bypass_ohm": bypass_r,
                            "prediction_kind": kind, "predicted_outcome": outcome,
                            "predicted_delta_ohm": delta})
    return predictions
