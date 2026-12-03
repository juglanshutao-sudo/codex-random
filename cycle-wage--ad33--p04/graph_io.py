"""Shared JSON contract. The verifier and solver share no graph algorithms."""
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple


class Edge(NamedTuple):
    id: str
    u: int
    v: int
    w: int


@dataclass(frozen=True)
class Graph:
    n: int
    edges: tuple[Edge, ...]


def configure_cli_integers():
    """The command-line process exchanges arbitrary-length decimal JSON integers."""
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)


def emit_json(value, stream, *, indent=None):
    """Emit a UTF-8-compatible byte stream, including escaped lone surrogates."""
    line = json.dumps(value, ensure_ascii=True, indent=indent) + "\n"
    stream.buffer.write(line.encode("ascii"))


def read_json(path):
    def unique_keys(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"重复的 JSON 字段 {key}")
            obj[key] = value
        return obj
    return json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=unique_keys)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"对象字段应为 {', '.join(keys)}")


def graph_from_json(obj):
    fields(obj, ("n", "edges"))
    n = obj["n"]
    if type(n) is not int or n < 0 or not isinstance(obj["edges"], list):
        raise ValueError("n 必须为非负整数，edges 必须为数组")
    seen = set()
    edges = []
    for raw in obj["edges"]:
        fields(raw, Edge._fields)
        edge = Edge(**raw)
        if not isinstance(edge.id, str) or not edge.id or edge.id in seen:
            raise ValueError("边 ID 必须是唯一的非空字符串")
        if type(edge.w) is not int:
            raise ValueError(f"边 {edge.id!r} 的权重必须为整数")
        if any(type(x) is not int or not 0 <= x < n for x in (edge.u, edge.v)):
            raise ValueError(f"边 {edge.id!r} 的端点越界或不是整数")
        seen.add(edge.id)
        edges.append(edge)
    return Graph(n, tuple(edges))
