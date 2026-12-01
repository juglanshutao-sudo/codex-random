"""Validated, single-producer/single-consumer SDF token-count model."""
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

MAX_PERIOD = 20_000


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    with Path(path).open("rb") as source:
        data = source.read(4_000_001)
    if len(data) > 4_000_000:
        raise ValueError("input file exceeds 4 MB limit")
    return json.loads(data.decode("utf8"), object_pairs_hook=unique_keys)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"))


@dataclass(frozen=True)
class Channel:
    name: str
    src: str
    dst: str
    prod: int
    cons: int
    initial: int = 0


@dataclass(frozen=True)
class Graph:
    actors: tuple
    channels: tuple

    def digest(self):
        model = {"actors": self.actors, "channels": [asdict(c) for c in self.channels]}
        return hashlib.sha256(canonical(model).encode()).hexdigest()


def valid_name(name):
    return isinstance(name, str) and name.isascii() and name.isidentifier() and len(name) <= 40


def parse(raw):
    if not isinstance(raw, dict) or set(raw) != {"actors", "channels"}:
        raise ValueError("graph must contain actors and channels")
    actors = raw["actors"]
    if not isinstance(actors, list) or not 1 <= len(actors) <= 32:
        raise ValueError("expected 1 to 32 actors")
    if not all(valid_name(a) for a in actors) or len(set(actors)) != len(actors):
        raise ValueError("actor names must be unique ASCII identifiers, at most 40 characters")
    edges = raw["channels"]
    if not isinstance(edges, list) or len(edges) > 96:
        raise ValueError("expected a channels array of up to 96 FIFO channels")
    channels = []
    names = set()
    required = {"name", "src", "dst", "prod", "cons"}
    for index, row in enumerate(edges):
        if not isinstance(row, dict) or not required <= row.keys() <= required | {"initial"}:
            raise ValueError(f"channel {index + 1}: missing or unexpected fields")
        edge = Channel(**row)
        if not valid_name(edge.name) or edge.name in names:
            raise ValueError(f"channel {index + 1}: invalid or duplicate channel name")
        if edge.src not in actors or edge.dst not in actors:
            raise ValueError(f"{edge.name}: unknown endpoint")
        for field in ("prod", "cons", "initial"):
            value = getattr(edge, field)
            if type(value) is not int or not int(field != "initial") <= value <= 10**12:
                raise ValueError(f"{edge.name}.{field}: invalid integer or exceeds 10^12 limit")
        names.add(edge.name)
        channels.append(edge)
    return Graph(tuple(actors), tuple(channels))
