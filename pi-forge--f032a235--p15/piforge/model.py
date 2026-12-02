"""Input and exponent notation shared by the solver and the certificate checker."""
import json
import re
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path


class Invalid(ValueError):
    """An invalid physical-variable table, power product or certificate."""


def expect(condition, message):
    if not condition:
        raise Invalid(message)


def keys(obj, required, optional=()):
    expect(isinstance(obj, dict), "expected an object")
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(required) - set(optional)
    expect(not missing, f"missing fields: {sorted(missing)}")
    expect(not unknown, f"unknown fields: {sorted(unknown)}")


def rational(value):
    if type(value) is int:
        return Fraction(value)
    expect(isinstance(value, str) and re.fullmatch(r"-?[0-9]+(?:/[0-9]+)?", value),
           f"expected integer or quoted p/q, got {value!r}")
    try:
        return Fraction(value)
    except (ZeroDivisionError, ValueError) as exc:
        raise Invalid(f"invalid rational {value!r}") from exc


def names(value, label):
    expect(isinstance(value, list), f"{label}: expected an array")
    expect(all(isinstance(x, str) and x.isidentifier() for x in value),
           f"{label}: names must be identifiers")
    expect(len(value) == len(set(value)), f"{label}: duplicate names")
    return value


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            expect(key not in result, f"duplicate JSON key: {key}")
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


@dataclass(frozen=True)
class Model:
    dimensions: list
    variables: list
    matrix: list
    repeating: list | None


def parse(raw):
    keys(raw, ("dimensions", "variables"), ("repeating",))
    dims = names(raw["dimensions"], "dimensions")
    rows = raw["variables"]
    expect(isinstance(rows, list) and rows, "variables: expected a nonempty array")
    for row in rows:
        keys(row, ("name", "powers"))
    variables = names([row["name"] for row in rows], "variables")
    vectors = [power_vector(row["powers"], dims) for row in rows]
    matrix = [list(row) for row in zip(*vectors)]
    repeating = None
    if "repeating" in raw:
        repeating = names(raw["repeating"], "repeating")
        expect(all(x in variables for x in repeating), "unknown repeating variable")
    return Model(dims, variables, matrix, repeating)


def power_vector(mapping, order):
    expect(isinstance(mapping, dict), "powers: expected an object")
    extra = mapping.keys() - set(order)
    expect(not extra, f"unknown powers: {sorted(extra)}")
    return [rational(mapping.get(name, 0)) for name in order]


def formula(variables, vector):
    numerator, denominator = [], []
    for name, power in zip(variables, vector):
        if power == 0:
            continue
        magnitude = abs(power)
        item = name
        if magnitude != 1:
            exponent = str(magnitude) if magnitude.denominator == 1 else f"({magnitude})"
            item += "^" + exponent
        (numerator if power > 0 else denominator).append(item)
    top = "*".join(numerator) or "1"
    bottom = "*".join(denominator)
    if len(denominator) > 1:
        bottom = "(" + bottom + ")"
    return top + "/" + bottom if bottom else top


def wire(matrix):
    return [[str(x) for x in row] for row in matrix]
