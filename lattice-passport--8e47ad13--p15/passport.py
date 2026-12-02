"""Decide membership in a two-dimensional integer lattice and return witnesses."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from math import gcd
from input_format import load_json, read_request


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


def obstruction(basis, target):
    """Find an integer linear functional separating a nonmember from the lattice."""
    x, y = target
    if not basis:
        normal, modulus = ([1, 0] if x else [0, 1]), 0
    elif len(basis) == 1:
        col = basis[0]
        g = gcd(col.x, col.y)
        if col.y * x != col.x * y:
            normal, modulus = [col.y // g, -col.x // g], 0
        elif col.y:
            normal, modulus = [0, 1], col.y
        else:
            normal, modulus = [1, 0], col.x
    else:
        horizontal, upper = basis
        if y % upper.y:
            normal, modulus = [0, 1], upper.y
        else:
            g = gcd(upper.y, upper.x)
            normal = [upper.y // g, -upper.x // g]
            modulus = horizontal.x * upper.y // g
    value = normal[0] * x + normal[1] * y
    return {"normal": normal, "modulus": modulus,
            "target_value": value % modulus if modulus else value}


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
        record = {"target": target, "member": remainder == [0, 0],
                        "basis_coordinates": q, "remainder": remainder,
                        "coefficients": weights}
        if not record["member"]:
            record["obstruction"] = obstruction(basis, target)
        results.append(record)
    return {"format": "lattice-passport/2", "rank": len(basis),
            "index": basis[0].x * basis[1].y if len(basis) == 2 else "infinite",
            "basis": [[p.x, p.y] for p in basis],
            "basis_coefficients": [[p.weights.get(i, 0) for i in range(count)] for p in basis],
            "results": results}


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
