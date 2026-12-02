"""Shared input grammar. Solver and checker use separate mathematical implementations."""
import json
from pathlib import Path


class Invalid(ValueError):
    pass


def require(test, message):
    if not test:
        raise Invalid(message)


def strict_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=strict_pairs,
                      parse_constant=lambda token: invalid_constant(token))


def invalid_constant(token):
    raise Invalid(f"unsupported JSON constant {token}")


def keys(obj, expected, context):
    require(isinstance(obj, dict) and set(obj) == set(expected),
            f"{context} requires exactly {', '.join(expected)}")


def name(value):
    return isinstance(value, str) and bool(value.strip())


def network_from(path):
    data = read_json(path)
    keys(data, ("events", "origin", "constraints"), "network")
    events = data["events"]
    require(isinstance(events, list) and events and all(map(name, events)),
            "events must be a nonempty list of nonblank names")
    known = set(events)
    require(len(known) == len(events), "duplicate event name")
    require(name(data["origin"]) and data["origin"] in known, "origin must name an event")
    require(isinstance(data["constraints"], list), "constraints must be a list")
    seen = set()
    for index, row in enumerate(data["constraints"]):
        keys(row, ("id", "from", "to", "min", "max"), f"constraint {index}")
        ident = row["id"]
        require(name(ident) and ident not in seen, f"duplicate or invalid ID at row {index}")
        seen.add(ident)
        for field in ("from", "to"):
            require(name(row[field]) and row[field] in known, f"{ident}: unknown {field} event")
        for side in ("min", "max"):
            require(row[side] is None or type(row[side]) is int,
                    f"{ident}: {side} must be an integer tick count or null")
        require(row["min"] is not None or row["max"] is not None, f"{ident}: both bounds absent")
    return data
