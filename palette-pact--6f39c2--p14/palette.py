#!/usr/bin/env python3
"""Finite, opaque sRGB theme optimization. Python standard library only."""
import argparse
from dataclasses import dataclass
from decimal import Decimal as D, DecimalException, localcontext
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional, where):
    require(isinstance(obj, dict), f"{where}: expected object")
    require(required <= obj.keys(), f"{where}: missing {sorted(required - obj.keys())}")
    require(obj.keys() <= required | optional,
            f"{where}: unknown keys {sorted(obj.keys() - required - optional)}")


def color(value):
    require(isinstance(value, str) and re.fullmatch(r"#[a-fA-F0-9]{6}", value),
            f"expected opaque #RRGGBB, got {value!r}")
    return value.lower()


def label(value):
    require(isinstance(value, str) and value.strip() and len(value) <= 100,
            "token and edge names must contain 1–100 characters")
    return value


def no_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def load_theme(path):
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    try:
        data = json.loads(text, object_pairs_hook=no_duplicates, parse_float=D)
    except DecimalException as exc:
        raise ValueError("JSON number exceeds supported decimal range") from exc
    return parse(data)


@dataclass(frozen=True)
class Token:
    original: str
    domain: tuple
    weight: int


@dataclass(frozen=True)
class Edge:
    id: str
    a: str
    b: str
    minimum: D


def parse(data):
    fields(data, {"tokens", "edges"}, set(), "theme")
    raw = data["tokens"]
    require(isinstance(raw, dict) and 1 <= len(raw) <= 48, "expected 1–48 tokens")
    tokens = {}
    for name in sorted(raw):
        label(name)
        t = raw[name]
        fields(t, {"original"}, {"candidates", "locked", "weight"}, name)
        original = color(t["original"])
        choices = t.get("candidates", [])
        require(isinstance(choices, list) and len(choices) <= 31, "expected up to 31 candidates")
        colors = {color(c) for c in choices} | {original}
        locked = t.get("locked", False)
        weight = t.get("weight", 1)
        require(type(locked) is bool, f"{name}: locked must be boolean")
        require(type(weight) is int and 1 <= weight <= 1000, f"{name}: weight must be 1–1000")
        tokens[name] = Token(original, (original,) if locked else tuple(sorted(colors)), weight)
    rows = data["edges"]
    require(isinstance(rows, list) and len(rows) <= 128, "expected up to 128 edges")
    edges = []
    seen = set()
    for row in rows:
        fields(row, {"id", "a", "b", "min"}, set(), "edge")
        eid = label(row["id"])
        require(eid not in seen, f"duplicate edge id: {eid}")
        seen.add(eid)
        a, b = label(row["a"]), label(row["b"])
        require(a in tokens and b in tokens, f"{eid}: unknown endpoint")
        threshold = row["min"]
        require(type(threshold) in (int, float, D), f"{eid}: min must be numeric")
        value = D(str(threshold))
        require(value.is_finite() and 1 <= value <= 21, f"{eid}: min must be in [1, 21]")
        require(value == value.quantize(D("0.00000001")), f"{eid}: min allows 8 decimal places")
        edges.append(Edge(eid, a, b, value))
    return tokens, edges


@lru_cache(maxsize=8192)
def rgb(hex_value):
    return tuple(int(hex_value[i:i+2], 16) for i in (1, 3, 5))


@lru_cache(maxsize=256)
def linear(byte):
    with localcontext() as ctx:
        ctx.prec = 55
        v = D(byte) / 255
        return v / D("12.92") if v <= D(".04045") else ((v + D(".055")) / D("1.055")) ** D("2.4")


@lru_cache(maxsize=8192)
def luminance(c):
    with localcontext() as ctx:
        ctx.prec = 50
        r, g, b = map(linear, rgb(c))
        return D(".2126") * r + D(".7152") * g + D(".0722") * b


@lru_cache(maxsize=65536)
def contrast(a, b):
    with localcontext() as ctx:
        ctx.prec = 45
        lo, hi = sorted((luminance(a), luminance(b)))
        return (hi + D(".05")) / (lo + D(".05"))


def cost(t, c):
    return t.weight * sum((a-b) ** 2 for a, b in zip(rgb(t.original), rgb(c)))


def search(tokens, edges, first=False, *, lex_bound=True):
    names = tuple(tokens)
    domains = {n: tokens[n].domain for n in names}
    neighbors = {n: {} for n in names}
    for e in edges:
        if e.a == e.b:
            if e.minimum > 1:
                return None, 1
            continue
        threshold = max(neighbors[e.a].get(e.b, 1), e.minimum)
        neighbors[e.a][e.b] = neighbors[e.b][e.a] = threshold
    costs = {n: {c: cost(tokens[n], c) for c in domains[n]} for n in names}
    best = None
    nodes = 0

    def visit(left, picked, total):
        nonlocal best, nodes
        nodes += 1
        bound = total + sum(min(costs[n][c] for c in values) for n, values in left.items())
        if best and bound > best[0]:
            return
        if lex_bound and best and bound == best[0]:
            # A tie must take a minimum-cost color in every remaining domain.
            # Their lexicographically first vector bounds every equal-cost completion.
            optimistic = tuple(picked[n] if n in picked else
                               min(left[n], key=lambda c: (costs[n][c], c)) for n in names)
            if optimistic >= best[1]:
                return
        if not left:
            key = (total, tuple(picked[n] for n in names))
            if best is None or key < best:
                best = key
            return
        name = min(left, key=lambda n: (len(left[n]), -len(neighbors[n]), n))
        for c in sorted(left[name], key=lambda x: (costs[name][x], x)):
            rest = dict(left)
            del rest[name]
            for adj, minimum in neighbors[name].items():
                if adj not in rest:
                    continue
                rest[adj] = tuple(x for x in rest[adj] if contrast(c, x) >= minimum)
                if not rest[adj]:
                    break
            else:
                picked[name] = c
                visit(rest, picked, total + costs[name][c])
                del picked[name]
                if first and best:
                    return

    visit(domains, {}, 0)
    if best is None:
        return None, nodes
    return (best[0], dict(zip(names, best[1]))), nodes


def components(tokens, edges):
    neighbors = {n: set() for n in tokens}
    active = [e for e in edges if e.minimum > 1]
    for e in active:
        neighbors[e.a].add(e.b)
        neighbors[e.b].add(e.a)
    remaining = set(tokens)
    for start in tokens:
        if start not in remaining:
            continue
        names = {start}
        todo = [start]
        while todo:
            new = neighbors[todo.pop()] - names
            names.update(new)
            todo.extend(new)
        remaining.difference_update(names)
        yield {n: tokens[n] for n in sorted(names)}, [e for e in active if e.a in names]


def solve(tokens, edges):
    colors = {}
    total = 0
    nodes = 0
    failed = None
    for group, constraints in components(tokens, edges):
        best, explored = search(group, constraints)
        nodes += explored
        if best is None:
            failed = group, constraints
            break
        total += best[0]
        colors.update(best[1])
    result = {"scope": "finite-opaque-srgb", "full_graph_nodes": nodes,
              "assignments_in_domain": math.prod(len(t.domain) for t in tokens.values())}
    if failed is None:
        colors = {n: colors[n] for n in tokens}
        lines = []
        for e in edges:
            before = contrast(tokens[e.a].original, tokens[e.b].original)
            after = contrast(colors[e.a], colors[e.b])
            lines.append({"id": e.id, "a": e.a, "b": e.b, "required": str(e.minimum),
                          "before": str(before), "after": str(after), "pass": after >= e.minimum})
        return dict(result, status="optimal", cost=total, colors=colors, edges=lines)
    # Removing constraints preserves feasibility. A single deletion pass yields an IIS.
    group, core = failed
    for edge in core[:]:
        trial = [e for e in core if e != edge]
        if search(group, trial, first=True)[0] is None:
            core = trial
    witnesses = {}
    for edge in core:
        feasible, _ = search(group, [e for e in core if e != edge], first=True)
        witnesses[edge.id] = {n: feasible[1].get(n, t.original) for n, t in tokens.items()}
    return dict(result, status="infeasible", conflict=[e.id for e in core],
                deletion_witnesses=witnesses)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("theme", help="input JSON file or - for stdin")
    args = parser.parse_args()
    try:
        answer = solve(*load_theme(args.theme))
        print(json.dumps(answer, ensure_ascii=True, indent=2))
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        print(f"palette: {exc}", file=sys.stderr)
        return 2
    return 0 if answer["status"] == "optimal" else 1


if __name__ == "__main__":
    raise SystemExit(main())
