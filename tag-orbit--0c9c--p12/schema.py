"""Shared input grammar only. The two transition implementations are separate."""
import json
from pathlib import Path

MAX_STEPS = 1_000_000
MAX_CELLS = 262_144
MAX_FILE = 2_000_000


def integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label} must be an integer in {low}..{high}")


def word(value, label):
    if not isinstance(value, str) or len(value) > MAX_CELLS or set(value) - {"0", "1"}:
        raise ValueError(f"{label} must be a binary string of at most {MAX_CELLS} bits")


def fields(obj, names):
    if type(obj) is not dict or set(obj) != set(names):
        raise ValueError("expected fields: " + ", ".join(names))


def inputs(machine, steps, cells):
    fields(machine, ["initial", "program"])
    integer(steps, 0, MAX_STEPS, "step limit")
    integer(cells, 0, MAX_CELLS, "queue limit")
    word(machine["initial"], "initial")
    if len(machine["initial"]) > cells:
        raise ValueError("initial queue exceeds cell limit")
    program = machine["program"]
    if type(program) is not list or not 1 <= len(program) <= 4096:
        raise ValueError("program must have 1..4096 appendants")
    for item in program:
        word(item, "appendant")
    if sum(map(len, program)) > MAX_CELLS:
        raise ValueError("program exceeds total bit limit")


def unique(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate JSON field: {k}")
        obj[k] = v
    return obj


def load(path):
    with Path(path).open("rb") as f:
        data = f.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError("input exceeds 2 MB")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    except RecursionError as e:
        raise ValueError("JSON nesting too deep") from e
