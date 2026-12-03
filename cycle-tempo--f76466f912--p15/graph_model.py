"""Input contract shared by the solver and its independent proof checker."""
import hashlib
import json
import sys
from dataclasses import dataclass, replace
from pathlib import Path


class DataError(ValueError):
    pass


def fields(obj, keys, label):
    if type(obj) is not dict or set(obj) != set(keys):
        raise DataError(f"{label} needs exactly these fields: {', '.join(keys)}")


def name(value, label):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise DataError(f"{label} must be a nonempty printable name")
    return value


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise DataError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def read_json(path):
    if path == "-":
        return json.load(sys.stdin, object_pairs_hook=pairs)
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=pairs)


@dataclass(frozen=True)
class Edge:
    id: str
    src: int
    dst: int
    weight: int


@dataclass(frozen=True)
class Graph:
    nodes: tuple
    edges: tuple

    def fingerprint(self):
        rows = sorted((e.id, self.nodes[e.src], self.nodes[e.dst], e.weight) for e in self.edges)
        payload = json.dumps([sorted(self.nodes), rows], separators=(",", ":"), ensure_ascii=True)
        return hashlib.sha256(payload.encode("ascii")).hexdigest()

    def changed(self, edge_id, weight):
        if not any(e.id == edge_id for e in self.edges):
            raise DataError(f"unknown edge ID: {edge_id!r}")
        return Graph(self.nodes, tuple(replace(e, weight=weight) if e.id == edge_id else e
                                       for e in self.edges))


def allow_derived_decimal_width(graph):
    """Budget CLI conversion digits for values derived from admitted weights."""
    getter = getattr(sys, "get_int_max_str_digits", None)
    if getter is None or getter() == 0:
        return
    n = len(graph.nodes)
    max_weight = max(abs(e.weight) for e in graph.edges)
    # b <= n; |a| <= n*max_weight. A simple transformed path has at most
    # n-1 edges, each of magnitude <= 2*n*max_weight.
    # The slack length of a return path additionally includes h[end]-h[start].
    bound = 4 * n * n * max(1, max_weight)
    digits = 1 + bound.bit_length() * 30103 // 100000
    if digits > getter():
        sys.set_int_max_str_digits(digits)


def reachable(adj):
    seen = {0}
    todo = [0]
    while todo:
        for v in adj[todo.pop()]:
            if v not in seen:
                seen.add(v)
                todo.append(v)
    return seen


def parse_graph(obj):
    fields(obj, ("nodes", "edges"), "graph")
    if type(obj["nodes"]) is not list or not obj["nodes"]:
        raise DataError("nodes must be a nonempty array")
    nodes = tuple(name(v, "node") for v in obj["nodes"])
    index = {v: i for i, v in enumerate(nodes)}
    if len(index) != len(nodes):
        raise DataError("duplicate node name")
    if type(obj["edges"]) is not list or not obj["edges"]:
        raise DataError("at least one edge is required for a cycle")
    ids = set()
    edges = []
    forward = [[] for _ in nodes]
    backward = [[] for _ in nodes]
    for row in obj["edges"]:
        fields(row, ("id", "from", "to", "weight"), "edge")
        eid = name(row["id"], "edge ID")
        if eid in ids:
            raise DataError(f"duplicate edge ID: {eid!r}")
        ids.add(eid)
        u, v = name(row["from"], "from"), name(row["to"], "to")
        if u not in index or v not in index:
            raise DataError(f"unknown endpoint on {eid!r}")
        w = row["weight"]
        if type(w) is not int:
            raise DataError(f"weight on {eid!r} must be a JSON integer")
        edges.append(Edge(eid, index[u], index[v], w))
        forward[index[u]].append(index[v])
        backward[index[v]].append(index[u])
    if len(reachable(forward)) != len(nodes) or len(reachable(backward)) != len(nodes):
        raise DataError("graph must be strongly connected")
    return Graph(nodes, tuple(edges))
