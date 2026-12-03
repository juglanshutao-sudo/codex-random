"""Shared input format only. Vertices have stable string identifiers."""
import json
from dataclasses import dataclass
from pathlib import Path


class FormatError(ValueError):
    pass


def read_json(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise FormatError(f"duplicate JSON key: {key}")
            obj[key] = value
        return obj

    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


@dataclass(frozen=True)
class Vertex:
    owner: int
    priority: int
    edges: tuple


def parse_game(data):
    if type(data) is not dict or set(data) != {"vertices"}:
        raise FormatError("expected object with vertices")
    if type(data["vertices"]) is not list or not data["vertices"]:
        raise FormatError("vertices must be a nonempty array")
    graph = {}
    for row in data["vertices"]:
        if type(row) is not dict or set(row) != {"id", "owner", "priority", "edges"}:
            raise FormatError("expected vertex with id, owner, priority, edges")
        name, owner, priority, edges = (row[k] for k in ("id", "owner", "priority", "edges"))
        if type(name) is not str or not name or name in graph:
            raise FormatError(f"missing or duplicate vertex ID: {name!r}")
        if type(owner) is not int or owner not in (0, 1):
            raise FormatError(f"{name}: owner must be 0 or 1")
        if type(priority) is not int or priority < 0:
            raise FormatError(f"{name}: priority must be a nonnegative integer")
        if type(edges) is not list or not edges or any(type(w) is not str for w in edges):
            raise FormatError(f"{name}: edges must be a nonempty list of IDs")
        if len(edges) != len(set(edges)):
            raise FormatError(f"{name}: duplicate edges")
        graph[name] = Vertex(owner, priority, tuple(edges))
    for name, vertex in graph.items():
        for w in vertex.edges:
            if w not in graph:
                raise FormatError(f"{name}: unknown successor {w!r}")
    return graph
