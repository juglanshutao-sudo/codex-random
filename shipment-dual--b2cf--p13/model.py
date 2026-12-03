"""Wire format shared by the CLI solver and the independent checker."""
import json
import os
import sys
from dataclasses import dataclass


def configure_cli_numbers():
    """Allow exact products typical of contracts. Honor explicit interpreter limits."""
    if not hasattr(sys, "set_int_max_str_digits"):
        return
    explicit_limit = ("int_max_str_digits" in sys._xoptions or
                      (not sys.flags.ignore_environment and "PYTHONINTMAXSTRDIGITS" in os.environ))
    if not explicit_limit:
        sys.set_int_max_str_digits(16384)


def render_json(value):
    # Finish all number conversions before sending the first byte to a pipeline.
    return json.dumps(value, indent=2, ensure_ascii=False)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_json(path):
    if path == "-":
        return json.load(sys.stdin, object_pairs_hook=unique_object)
    with open(path, encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=unique_object)


def fields(value, keys, label):
    if not isinstance(value, dict) or value.keys() != set(keys):
        raise ValueError(f"{label}: expected exactly {', '.join(keys)}")


def integer(value, label):
    if type(value) is not int:
        raise ValueError(f"{label}: expected an integer")
    return value


def identifier(value, label):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"{label}: expected a nonblank printable name")
    return value


@dataclass(frozen=True)
class Arc:
    name: str
    tail: str
    head: str
    lower: int
    upper: int
    cost: int


@dataclass(frozen=True)
class Network:
    supplies: dict
    arcs: tuple


def parse_network(data):
    fields(data, ("supplies", "arcs"), "network")
    supplies = data["supplies"]
    if not isinstance(supplies, dict) or not supplies:
        raise ValueError("supplies: expected at least one node")
    for node, supply in supplies.items():
        identifier(node, "node")
        integer(supply, f"supply of {node}")
    if not isinstance(data["arcs"], list):
        raise ValueError("arcs: expected a list")
    names = set()
    arcs = []
    for index, item in enumerate(data["arcs"]):
        label = f"arc[{index}]"
        fields(item, ("id", "from", "to", "lower", "upper", "cost"), label)
        name = identifier(item["id"], label)
        if name in names:
            raise ValueError(f"duplicate arc id {name!r}")
        names.add(name)
        tail = identifier(item["from"], f"{name} from")
        head = identifier(item["to"], f"{name} to")
        if tail not in supplies or head not in supplies:
            raise ValueError(f"{name}: unknown endpoint")
        lo, hi, cost = [integer(item[key], f"{name} {key}")
                        for key in ("lower", "upper", "cost")]
        if not 0 <= lo <= hi:
            raise ValueError(f"{name}: require 0 <= lower <= upper")
        arcs.append(Arc(name, tail, head, lo, hi, cost))
    return Network(supplies, tuple(arcs))
