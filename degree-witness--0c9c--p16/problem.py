"""The public JSON format, shared by the constructor and standalone checker."""
import json
from pathlib import Path


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON field {key!r}")
        obj[key] = value
    return obj


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_fields)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names):
        raise ValueError(f"Expected fields {', '.join(names)}")


def integer(n):
    return type(n) is int and n >= 0


def sides(problem):
    fields(problem, ("left", "right"))
    result = []
    for side in ("left", "right"):
        nodes = problem[side]
        if not isinstance(nodes, list):
            raise ValueError(f"{side} must be a list")
        degrees = {}
        for node in nodes:
            fields(node, ("id", "degree"))
            key = node["id"]
            if not isinstance(key, str) or not key.strip() or not key.isprintable():
                raise ValueError(f"Expected a printable, nonblank {side} id")
            if key in degrees:
                raise ValueError(f"Repeated {side} id {key!r}")
            if not integer(node["degree"]):
                raise ValueError(f"Expected a nonnegative integer degree for {key!r}")
            degrees[key] = node["degree"]
        result.append(degrees)
    return result
