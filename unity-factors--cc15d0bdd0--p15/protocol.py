"""JSON protocol shared by producer and verifier. Coefficients ascend from x^0."""
import json
import re
import sys
from pathlib import Path

# The local CLI supports decimal integers beyond CPython's default digit ceiling.
if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def read(path):
    source = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    return json.loads(source, object_pairs_hook=unique_pairs)


def keys(value, expected):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError("expected fields: " + ", ".join(expected))


def integer(value):
    if type(value) is int:
        return value
    if type(value) is str and re.fullmatch(r"-?(?:0|[1-9][0-9]*)", value):
        return int(value)
    raise ValueError("coefficients must be integers or decimal integer strings")


def polynomial(values, *, canonical=False):
    if type(values) is not list or not values:
        raise ValueError("expected a nonempty coefficient array, constant first")
    coeffs = [integer(v) for v in values]
    if canonical and (coeffs[-1] == 0 or [str(c) for c in coeffs] != values):
        raise ValueError("certificate polynomial must use normalized decimal strings")
    while coeffs and coeffs[-1] == 0:
        coeffs.pop()
    if not coeffs:
        raise ValueError("zero polynomial has no finite root multiplicities")
    return coeffs


def request(spec):
    keys(spec, ("coefficients", "orders"))
    bounds = spec["orders"]
    if (type(bounds) is not list or len(bounds) != 2
            or any(type(i) is not int for i in bounds)
            or not 1 <= bounds[0] <= bounds[1]):
        raise ValueError("orders must be an inclusive pair of positive integers [low, high]")
    return polynomial(spec["coefficients"]), tuple(bounds)
