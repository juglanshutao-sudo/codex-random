"""Input format shared by the solver and the stand-alone certificate checker."""
import json
import sys
from pathlib import Path


def read_json(filename):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"repeated JSON key {key!r}")
            obj[key] = value
        return obj

    data = sys.stdin.read() if filename == "-" else Path(filename).read_text(encoding="utf-8")
    try:
        return json.loads(data, object_pairs_hook=unique)
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds the supported depth") from exc


def graph(data):
    if not isinstance(data, dict) or set(data) != {"vertices", "edges"}:
        raise ValueError("graph requires vertices and edges")
    vertices, edges = data["vertices"], data["edges"]
    if not isinstance(vertices, list) or not isinstance(edges, list):
        raise ValueError("vertices and edges must be arrays")
    adj = {}
    for v in vertices:
        if not isinstance(v, str) or not v or not v.isprintable() or v in adj:
            raise ValueError(f"invalid or repeated vertex {v!r}")
        adj[v] = set()
    for i, edge in enumerate(edges):
        if not isinstance(edge, list) or len(edge) != 2:
            raise ValueError(f"edge {i+1} requires two endpoints")
        a, b = edge
        if any(not isinstance(v, str) or v not in adj for v in edge):
            raise ValueError(f"edge {i+1} has an undeclared endpoint")
        if a == b or b in adj[a]:
            raise ValueError(f"loop or repeated edge {a!r} -- {b!r}")
        adj[a].add(b)
        adj[b].add(a)
    return adj


def components(adj, vertices):
    remaining = set(vertices)
    for root in sorted(remaining):
        if root not in remaining:
            continue
        group, stack = {root}, [root]
        remaining.remove(root)
        while stack:
            new = adj[stack.pop()] & remaining
            remaining.difference_update(new)
            group.update(new)
            stack.extend(new)
        yield group
