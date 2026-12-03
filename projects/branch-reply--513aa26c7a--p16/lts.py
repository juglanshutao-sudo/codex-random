"""Finite labelled transition systems. Identifiers and actions can be JSON values."""
from dataclasses import dataclass
from decimal import Decimal
import hashlib
import json
from pathlib import Path


class Invalid(ValueError):
    pass


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise Invalid(f"重复的 JSON 字段 {key!r}")
        obj[key] = value
    return obj


def bad_constant(token):
    raise Invalid(f"无效的 JSON 数 {token}")


def read_json(path):
    raw = Path(path).read_bytes()
    data = json.loads(raw.decode("utf-8"), parse_float=Decimal,
                      parse_constant=bad_constant, object_pairs_hook=unique_fields)
    return data, hashlib.sha256(raw).hexdigest()


def key(value):
    """Hashable JSON semantics. Tag booleans because Python equates True and 1."""
    if value is None:
        return ("null",)
    if type(value) is bool:
        return ("boolean", value)
    if isinstance(value, (int, Decimal)):
        return ("number", value)
    if isinstance(value, str):
        return ("string", value)
    if isinstance(value, list):
        return ("array", tuple(key(item) for item in value))
    return ("object", tuple(sorted((k, key(v)) for k, v in value.items())))


def show(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(map(show, value)) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(show(k) + ": " + show(v) for k, v in value.items()) + "}"
    # Keep Chinese readable, while lone surrogates cannot break a terminal write.
    return json.dumps(value, ensure_ascii=False).encode("utf-8", "backslashreplace").decode()


@dataclass(frozen=True)
class Edge:
    row: int
    label: tuple
    target: int


class Graph:
    def __init__(self, data, digest):
        if not isinstance(data, dict) or set(data) != {"states", "initial", "transitions"}:
            raise Invalid("图必须且仅能包含 states、initial、transitions")
        self.states = data["states"]
        if not isinstance(self.states, list) or not self.states:
            raise Invalid("states 须为非空数组")
        ids = {key(v): i for i, v in enumerate(self.states)}
        if len(ids) != len(self.states):
            raise Invalid("states 中存在重复标识")
        if key(data["initial"]) not in ids:
            raise Invalid("初态未在 states 声明")
        self.initial = ids[key(data["initial"])]
        self.sha256 = digest
        rows = data["transitions"]
        if not isinstance(rows, list):
            raise Invalid("transitions 须为数组")
        self.out = [[] for _ in ids]
        self.matches = [{} for _ in ids]
        self.rows = rows
        seen = set()
        for row, triple in enumerate(rows):
            if not isinstance(triple, list) or len(triple) != 3:
                raise Invalid(f"transitions[{row}] 须含起点、动作、终点")
            source, action, dest = map(key, triple)
            if source not in ids or dest not in ids:
                raise Invalid(f"transitions[{row}] 引用未声明的状态")
            identity = (source, action, dest)
            if identity in seen:
                continue
            seen.add(identity)
            edge = Edge(row, action, ids[dest])
            self.out[ids[source]].append(edge)
            self.matches[ids[source]].setdefault(action, []).append(edge)


def load_graph(path):
    data, digest = read_json(path)
    return Graph(data, digest)
