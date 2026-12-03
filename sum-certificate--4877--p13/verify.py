"""Portable positive certificate checker; uses only the Python standard library."""
from fractions import Fraction as F
from math import comb
import json
import sys


def polynomial(obj):
    if not isinstance(obj, list) or not 1 <= len(obj) <= 160:
        raise ValueError("invalid coefficient array")
    if any(not isinstance(v, str) or len(v) > 4096 for v in obj):
        raise ValueError("invalid coefficient")
    return [F(v) for v in obj]


def product(*factors):
    values = [F(1)]
    for p in factors:
        row = [F(0)] * (len(values) + len(p) - 1)
        for i, a in enumerate(values):
            for j, b in enumerate(p):
                row[i+j] += a*b
        values = row
    return values


def shifted(p):
    return [sum(p[j]*comb(j, i) for j in range(i, len(p))) for i in range(len(p))]


def check(proof):
    if proof["schema"] != "forward-gosper/1":
        raise ValueError("unknown schema")
    p, q, u, v = [polynomial(proof[key][part]) for key in ("ratio", "multiplier")
                  for part in ("num", "den")]
    if not all(any(factor) for factor in (p, q, v)):
        raise ValueError("zero ratio or denominator")
    # r*R(n+1) - R - 1, multiplied by q(n)*v(n)*v(n+1).
    from itertools import zip_longest
    numerator_terms = (product(p, shifted(u), v), product(q, u, shifted(v)),
                       product(q, v, shifted(v)))
    return all(lhs == first + second for lhs, first, second in
               zip_longest(*numerator_terms, fillvalue=F(0)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python verify.py REPORT.json")
    try:
        with open(sys.argv[1], encoding="utf8") as f:
            report = json.load(f)
        ok = check(report.get("proof", report))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, ZeroDivisionError) as err:
        sys.exit(f"INVALID: {err}")
    print("VALID polynomial identity" if ok else "INVALID polynomial identity")
    sys.exit(0 if ok else 1)
