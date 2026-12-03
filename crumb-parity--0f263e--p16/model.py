"""Validated exact input shared by the allocator and the auditor."""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json
import re

PEOPLE = ("A", "B", "C")
NUMBER = re.compile(r"[+-]?(?:[0-9]+/[0-9]+|[0-9]+(?:\.[0-9]+)?)\Z")


def exact(x):
    if type(x) is int or (isinstance(x, str) and NUMBER.fullmatch(x)):
        try:
            return Fraction(x)
        except ZeroDivisionError:
            pass
    raise ValueError(f"expected an integer, decimal string, or fraction string, got {x!r}")


def read_json(path):
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f"duplicate JSON key {k!r}")
            obj[k] = v
        return obj

    with open(path, encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=unique)


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


@dataclass(frozen=True)
class Cake:
    grid: tuple
    densities: dict
    ranks: dict

    @classmethod
    def parse(cls, data):
        if not isinstance(data, dict) or not {"bounds", "density"} <= set(data) <= {"bounds", "density", "tie_order"}:
            raise ValueError("input fields: bounds, density, optional tie_order")
        if not isinstance(data["bounds"], list):
            raise ValueError("bounds must be a list")
        grid = tuple(map(exact, data["bounds"]))
        if len(grid) < 2 or grid[0] != 0 or grid[-1] != 1 or any(a >= b for a, b in zip(grid, grid[1:])):
            raise ValueError("bounds must increase strictly from 0 to 1")
        rows, ranks = {}, {}
        densities, preferences = data["density"], data.get("tie_order", {})
        if not isinstance(densities, dict) or set(densities) != set(PEOPLE):
            raise ValueError("density requires exactly A, B, C")
        if not isinstance(preferences, dict) or not set(preferences) <= set(PEOPLE):
            raise ValueError("tie_order may contain only A, B, C")
        for person in PEOPLE:
            row = densities[person]
            if not isinstance(row, list) or len(row) != len(grid) - 1:
                raise ValueError(f"{person}: one density required per interval")
            rows[person] = tuple(map(exact, row))
            if any(d < 0 for d in rows[person]):
                raise ValueError(f"{person}: densities must be nonnegative")
            choices = preferences.get(person, {})
            if not isinstance(choices, dict) or not set(choices) <= {"main", "tail"}:
                raise ValueError(f"{person}: tie_order phases are main or tail")
            ranks[person] = {}
            for phase in ("main", "tail"):
                order = choices.get(phase, [1, 2, 3])
                if not isinstance(order, list) or any(type(n) is not int for n in order) or sorted(order) != [1, 2, 3]:
                    raise ValueError(f"{person}/{phase}: tie order must be a permutation of [1,2,3]")
                ranks[person][phase] = tuple(order)
        return cls(grid, rows, ranks)

    def digest(self):
        normalized = {"bounds": list(map(str, self.grid)),
                      "density": {k: list(map(str, row)) for k, row in self.densities.items()},
                      "tie_order": self.ranks}
        return sha256(json.dumps(normalized, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
