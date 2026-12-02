"""Input contract shared by the producer and checker. No optimization logic."""
import json
import re
from pathlib import Path


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"repeated JSON key {key!r}")
        result[key] = value
    return result


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique_keys)


def normalize(source):
    if type(source) is not dict:
        raise ValueError("expected a JSON object")
    allowed = {"variables", "on", "dc", "term_cost", "literal_costs"}
    if set(source) - allowed or not {"variables", "on"} <= source.keys():
        raise ValueError("expected variables, on, and optionally dc, term_cost, literal_costs")
    names = source["variables"]
    if type(names) is not list or not 1 <= len(names) <= 4:
        raise ValueError("use 1 to 4 variables")
    if any(type(s) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", s)
           for s in names) or len(set(names)) != len(names):
        raise ValueError("variable names must be distinct ASCII identifiers of 1–32 characters")
    rows = {}
    for key in ("on", "dc"):
        group = source.get(key, [])
        if (type(group) is not list or
                any(type(r) is not int or not 0 <= r < 2**len(names) for r in group)
                or len(set(group)) != len(group)):
            raise ValueError(f"{key} requires distinct integer minterms in range")
        rows[key] = sorted(group)
    if set(rows["on"]) & set(rows["dc"]):
        raise ValueError("ON and DC overlap")
    base = source.get("term_cost", 1)
    costs = source.get("literal_costs", {})
    if type(costs) is not dict or set(costs) - set(names):
        raise ValueError("literal_costs must map variable names to pairs")
    weights = {}
    for name in names:
        pair = costs.get(name, [1, 1])
        if type(pair) is not list or len(pair) != 2:
            raise ValueError(f"{name} needs [negative literal cost, positive literal cost]")
        weights[name] = pair
    if any(type(n) is not int or not 1 <= n <= 10**6
           for n in [base] + [w for pair in weights.values() for w in pair]):
        raise ValueError("term and literal costs must be integers in [1, 1000000]")
    return {"variables": names, **rows, "term_cost": base, "literal_costs": weights}


def render(cubes, names):
    terms = []
    for cube in cubes:
        terms.append(" & ".join(("~" if bit == "0" else "") + name
                                for bit, name in zip(cube, names) if bit != "-") or "1")
    return " | ".join(terms) or "0"
