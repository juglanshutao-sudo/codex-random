"""Decide membership in a two-dimensional integer lattice and return witnesses."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Column:
    x: int
    y: int
    weights: dict[int, int]

    def at(self, axis):
        return self.y if axis == 1 else self.x


def combine(a, left, b, right):
    """Combine lattice columns and their coordinates in the input presentation."""
    weights = {i: a * v for i, v in left.weights.items()} if a else {}
    if b:
        for i, v in right.weights.items():
            weights[i] = weights.get(i, 0) + b * v
    return Column(a * left.x + b * right.x, a * left.y + b * right.y,
                  {i: v for i, v in weights.items() if v})


def bezout(a, b):
    u, v, w, z = 1, 0, 0, 1
    while b:
        q, r = divmod(a, b)
        a, b, u, v, w, z = b, r, w, z, u - q*w, v - q*z
    return (a, u, v) if a > 0 else (-a, -u, -v)


def eliminate(columns, axis):
    """Split off a positive pivot. Remaining nonzero columns vanish on axis."""
    pivot = None
    kernel = []
    for col in columns:
        b = col.at(axis)
        if b == 0:
            if col.x or col.y:
                kernel.append(col)
            continue
        if pivot is None:
            pivot = col if b > 0 else combine(-1, col, 0, col)
            continue
        a = pivot.at(axis)
        if b % a == 0:
            null = combine(1, col, -(b // a), pivot)
        else:
            g, u, v = bezout(a, b)
            null = combine(-(b // g), pivot, a // g, col)
            pivot = combine(u, pivot, v, col)
        if null.x or null.y:
            kernel.append(null)
    return pivot, kernel


def hermite(generators):
    columns = [Column(x, y, {i: 1}) for i, (x, y) in enumerate(generators)]
    y_pivot, horizontal = eliminate(columns, 1)
    x_pivot, _ = eliminate(horizontal, 0)
    if x_pivot and y_pivot:
        q = y_pivot.x // x_pivot.x
        y_pivot = combine(1, y_pivot, -q, x_pivot)
    return [p for p in (x_pivot, y_pivot) if p is not None]


def reduce_target(basis, target):
    x, y = target
    quotients = [0] * len(basis)
    for i in reversed(range(len(basis))):
        col = basis[i]
        q = y // col.y if col.y else x // col.x
        x -= q * col.x
        y -= q * col.y
        quotients[i] = q
    return quotients, [x, y]


def solve(request):
    generators, targets = read_request(request)
    basis = hermite(generators)
    count = len(generators)
    results = []
    for target in targets:
        q, remainder = reduce_target(basis, target)
        weights = [0] * count
        for multiple, col in zip(q, basis):
            for i, weight in col.weights.items():
                weights[i] += multiple * weight
        results.append({"target": target, "member": remainder == [0, 0],
                        "basis_coordinates": q, "remainder": remainder,
                        "coefficients": weights})
    return {"rank": len(basis),
            "index": basis[0].x * basis[1].y if len(basis) == 2 else "infinite",
            "basis": [[p.x, p.y] for p in basis],
            "basis_coefficients": [[p.weights.get(i, 0) for i in range(count)] for p in basis],
            "results": results}


def read_request(request):
    if not isinstance(request, dict) or set(request) != {"generators", "targets"}:
        raise ValueError("request must have exactly generators and targets")
    for key, seq in request.items():
        if not isinstance(seq, list):
            raise ValueError(f"{key} must be an array")
        for i, v in enumerate(seq):
            if not isinstance(v, list) or len(v) != 2 or any(type(x) is not int for x in v):
                raise ValueError(f"{key}[{i}] must be a pair of JSON integers")
    return request["generators"], request["targets"]


def unique_fields(items):
    data = {}
    for key, value in items:
        if key in data:
            raise ValueError(f"duplicate field {key!r}")
        data[key] = value
    return data


def load_json(path):
    if path == "-":
        return json.load(sys.stdin, object_pairs_hook=unique_fields)
    with Path(path).open(encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=unique_fields)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", help="JSON file, or - for standard input")
    args = parser.parse_args()
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)
    try:
        data = solve(load_json(args.request))
        print(json.dumps(data, ensure_ascii=True, indent=2))
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(2, f"passport: {exc}\n")


if __name__ == "__main__":
    main()
