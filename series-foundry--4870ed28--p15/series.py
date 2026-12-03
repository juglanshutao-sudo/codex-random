#!/usr/bin/env python3
"""Exact arithmetic for finite jets over Q. Run --help for the CLI."""
import argparse
import json
import re
import sys
from fractions import Fraction as Q
from pathlib import Path


class Invalid(ValueError):
    """Invalid case or certificate."""


def positive(value, name):
    if type(value) is not int or value < 1:
        raise Invalid(f"{name} must be a positive integer")
    return value


def fraction(value):
    if type(value) is int:
        return Q(value)
    if isinstance(value, str) and re.fullmatch(r"[+-]?[0-9]+(?:/[0-9]+)?", value):
        try:
            return Q(value)
        except ZeroDivisionError:
            raise Invalid("coefficient denominator must be nonzero") from None
    raise Invalid(f"expected an integer or a quoted rational such as \"-3/4\", got {value!r}")


def keys(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise Invalid("expected a JSON object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise Invalid(f"missing keys {sorted(missing)}, unexpected keys {sorted(extra)}")


def jet(spec):
    keys(spec, ("precision", "coefficients"))
    p = positive(spec["precision"], "input precision")
    terms = spec["coefficients"]
    if not isinstance(terms, list) or len(terms) > p:
        raise Invalid("coefficients must be an array of at most precision entries")
    return [fraction(v) for v in terms] + [Q(0)] * (p - len(terms))


def order(f):
    return next((i for i, a in enumerate(f) if a), len(f))


def product(f, g, n):
    h = [Q(0)] * n
    for i, a in enumerate(f[:n]):
        if a:
            for j, b in enumerate(g[:n-i]):
                if b:
                    h[i+j] += a * b
    return h


def compose(f, g, n):
    """Horner evaluation on canonical representatives in Q[x]/(x^n)."""
    h = [Q(0)] * n
    for a in reversed(f[:n]):
        h = product(h, g, n)
        h[0] += a
    return h


def reciprocal(f, n):
    g = [1 / f[0]]
    for k in range(1, n):
        g.append(-sum(f[i] * g[k-i] for i in range(1, k+1)) / f[0])
    return g


def revert(f, n):
    """power[j][k] = [x^k]g^j, dependent only on earlier g for j >= 2."""
    powers = [[Q(0)] * n for _ in range(n)]
    g = [Q(0)] * n
    rows = []
    for k in range(1, n):
        for j in range(2, k+1):
            powers[j][k] = sum(g[i] * powers[j-1][k-i] for i in range(1, k-j+2))
        known = sum((f[j] * powers[j][k] for j in range(2, k+1)), Q(0))
        target = int(k == 1)
        g[k] = (target - known) / f[1]
        powers[1][k] = g[k]
        rows.append({"degree": k, "known": str(known), "linear": str(f[1]),
                     "target": str(target), "coefficient": str(g[k])})
    return g, rows


def parse_case(spec):
    unary = ("revert", "reciprocal")
    binary = ("add", "subtract", "multiply", "compose")
    if not isinstance(spec, dict) or spec.get("operation") not in unary + binary:
        raise Invalid("operation must be one of " + ", ".join(unary + binary))
    op = spec["operation"]
    keys(spec, ("operation", "f") if op in unary else ("operation", "f", "g"), ("precision",))
    f = jet(spec["f"])
    g = jet(spec["g"]) if op in binary else []
    if op == "revert" and (len(f) < 2 or f[0] != 0 or f[1] == 0):
        raise Invalid("revert requires precision >= 2, zero constant and nonzero linear coefficient")
    if op == "reciprocal" and not f[0]:
        raise Invalid("reciprocal requires a nonzero constant coefficient")
    if op == "compose" and g[0]:
        raise Invalid("composition requires zero inner constant: the unknown outer tail would affect degree 0")
    bound = len(f)
    if op in ("add", "subtract"):
        bound = min(len(f), len(g))
    elif op == "multiply":
        bound = min(len(f) + order(g), len(g) + order(f))
    elif op == "compose":
        r = order(g)
        bound = len(f) * r
        first = next((i for i in range(1, len(f)) if f[i]), None)
        if first is not None:
            bound = min(bound, len(g) + (first - 1) * r)
    n = positive(spec.get("precision", bound), "target precision")
    if n > bound:
        raise Invalid(f"target precision {n} exceeds guaranteed precision {bound}")
    return op, f, g, n, bound


def canonical(a):
    return [str(x) for x in a]


def identity(n):
    a = [Q(0)] * n
    if n > 1:
        a[1] = Q(1)
    return a


def solve(spec):
    op, f, g, n, bound = parse_case(spec)
    data = {"operation": op, "precision": n, "guaranteed_precision": bound}
    if op == "revert":
        value, rows = revert(f, n)
        data["steps"] = rows
        data["f_of_g"] = canonical(compose(f, value, n))
        data["g_of_f"] = canonical(compose(value, f, n))
    elif op == "reciprocal":
        value = reciprocal(f, n)
        data["f_times_g"] = canonical(product(f, value, n))
    elif op == "multiply":
        value = product(f, g, n)
    elif op == "compose":
        value = compose(f, g, n)
    elif op == "add":
        value = [a+b for a, b in zip(f[:n], g[:n])]
    else:
        value = [a-b for a, b in zip(f[:n], g[:n])]
    data["coefficients"] = canonical(value)
    return data


def verify(spec, cert):
    """Validate against the supplied original case, without calling the inverse solver."""
    op, f, _, n, bound = parse_case(spec)
    if op not in ("revert", "reciprocal"):
        raise Invalid("verify expects a revert or reciprocal case")
    fields = ("steps", "f_of_g", "g_of_f") if op == "revert" else ("f_times_g",)
    keys(cert, ("operation", "precision", "guaranteed_precision", "coefficients", *fields))
    for field, expected in (("operation", op), ("precision", n), ("guaranteed_precision", bound)):
        if type(cert[field]) is not type(expected) or cert[field] != expected:
            raise Invalid(f"certificate {field} differs from case")
    raw = cert["coefficients"]
    if not isinstance(raw, list) or len(raw) != n:
        raise Invalid("certificate must include exactly precision coefficients")
    g = [fraction(x) for x in raw]
    if op == "reciprocal":
        # Independent Cauchy diagonals, without the reciprocal solver or its product routine.
        claimed = cert["f_times_g"]
        if not isinstance(claimed, list) or len(claimed) != n:
            raise Invalid("f_times_g must include exactly precision coefficients")
        for k in range(n):
            actual = sum(f[i] * g[k-i] for i in range(k+1))
            if str(actual) != claimed[k]:
                raise Invalid(f"f_times_g differs from the recomputed product at degree {k}")
            if actual != int(k == 0):
                raise Invalid(f"product differs from the unit at degree {k}")
        return
    if g[0]:
        raise Invalid("candidate inverse must have zero constant coefficient")
    left, right = compose(f, g, n), compose(g, f, n)
    for key, actual in (("f_of_g", left), ("g_of_f", right)):
        if cert[key] != canonical(actual):
            raise Invalid(f"{key} differs from the recomputed composition")
        if actual != identity(n):
            k = next(i for i, (a, b) in enumerate(zip(actual, identity(n))) if a != b)
            raise Invalid(f"{key} differs from x at degree {k}")
    if not isinstance(cert["steps"], list) or len(cert["steps"]) != n-1:
        raise Invalid("certificate must include one equation per positive degree")
    for k, row in enumerate(cert["steps"], start=1):
        # Because f(0)=g(0)=0, g[k] appears only in the linear term of degree k.
        expected = {"degree": k, "known": str(left[k] - f[1]*g[k]), "linear": str(f[1]),
                    "target": str(int(k == 1)), "coefficient": str(g[k])}
        if row != expected or type(row["degree"]) is not int:
            raise Invalid(f"incorrect equation at degree {k}")


def polynomial(terms, n):
    pieces = []
    for i, a in enumerate(map(Q, terms)):
        if a:
            sign = "-" if a < 0 else "+"
            c = str(abs(a)) if i == 0 or abs(a) != 1 else ""
            monomial = "" if i == 0 else ("x" if i == 1 else f"x^{i}")
            pieces.append((sign, c + monomial))
    head = "".join(((" - " if i else "-") if s == "-" else (" + " if i else "")) + t
                   for i, (s, t) in enumerate(pieces))
    return f"{head or '0'} + O(x^{n})"


def report(d):
    n = d["precision"]
    print(f"{d['operation']}  ·  Q[x]/(x^{n})  ·  输入保证到 O(x^{d['guaranteed_precision']})")
    print("结果 =", polynomial(d["coefficients"], n))
    if "steps" in d:
        print("\n阶 k    已知贡献 Rₖ    线性系数 a₁    目标 δₖ₁    解 bₖ")
        for r in d["steps"]:
            print(f"{r['degree']:>4} {r['known']:>14} {r['linear']:>14} "
                  f"{r['target']:>12} {r['coefficient']:>10}")
    for key, label in (("f_of_g", "f(g(x))"), ("g_of_f", "g(f(x))"), ("f_times_g", "f(x)g(x)")):
        if key in d:
            print(label, "=", polynomial(d[key], n))


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise Invalid(f"duplicate JSON key {key!r}")
        obj[key] = value
    return obj


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run", help="read a JSON case and compute its result")
    run.add_argument("case")
    run.add_argument("--json", action="store_true", help="emit a machine-readable result/certificate")
    check = sub.add_parser("verify", help="replay a compositional or multiplicative inverse certificate against its case")
    check.add_argument("case")
    check.add_argument("certificate")
    args = parser.parse_args()
    try:
        case = read(args.case)
        if args.action == "verify":
            verify(case, read(args.certificate))
            if case["operation"] == "reciprocal":
                print("通过：逐阶重算 f(x)g(x)，乘积等于单位元。")
            else:
                print("通过：各阶方程、f(g(x)) 和 g(f(x)) 均已按原输入重算。")
        else:
            result = solve(case)
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                report(result)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"错误: {exc}\n")


if __name__ == "__main__":
    main()
