"""Exact variable-order cost and level-width spectra for ordinary single-output ROBDDs."""
import argparse
import ast
import json
import re
import sys
from collections import Counter
from functools import cache
from operator import and_, or_, xor
from pathlib import Path

LIMIT = 9
BINARY = {ast.BitAnd: and_, ast.BitXor: xor, ast.BitOr: or_}


class Formula:
    def __init__(self, text):
        if not isinstance(text, str) or len(text) > 2048 or not re.fullmatch(r"[a-zA-Z0-9_~&|^() \t\r\n]+", text):
            raise ValueError("use 1–2048 characters: ASCII names, 0, 1, ~, &, ^, | and parentheses")
        # Tokenize the public language before handing precedence to the AST.
        # Prefix every identifier to permit names such as "in" and "True".
        tokens = re.findall(r"[A-Za-z_][A-Za-z_0-9]*|[0-9][A-Za-z_0-9]*|[~&|^()]", text)
        normalized = []
        for token in tokens:
            if token in ("True", "False", "None"):
                raise ValueError("reserved literal; use 0 or 1")
            if token[0].isdigit() and token not in ("0", "1"):
                raise ValueError("Boolean constants must be written as 0 or 1")
            normalized.append("v_" + token if re.match(r"[A-Za-z_]", token) else token)
        try:
            self.root = ast.parse(" ".join(normalized), mode="eval").body
        except (SyntaxError, RecursionError) as error:
            raise ValueError("invalid Boolean expression syntax") from error
        names = set()

        def check(node, depth):
            if depth > 64:
                raise ValueError("expression depth exceeds 64")
            if isinstance(node, ast.Name):
                names.add(node.id[2:])
            elif isinstance(node, ast.Constant) and type(node.value) is int and node.value in (0, 1):
                return
            elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
                check(node.operand, depth + 1)
            elif isinstance(node, ast.BinOp) and type(node.op) in BINARY:
                check(node.left, depth + 1)
                check(node.right, depth + 1)
            else:
                raise ValueError("allowed operators are ~, &, ^, |; constants are 0 or 1")
        check(self.root, 0)
        self.names = sorted(names)

    def truth(self, names):
        if len(names) > LIMIT:
            raise ValueError(f"at most {LIMIT} distinct variables are supported")
        rows = 1 << len(names)
        ones = (1 << rows) - 1
        planes = {v: sum(((row >> i) & 1) << row for row in range(rows))
                  for i, v in enumerate(names)}

        def visit(node):
            if isinstance(node, ast.Name):
                return planes[node.id[2:]]
            if isinstance(node, ast.Constant):
                return ones if node.value else 0
            if isinstance(node, ast.UnaryOp):
                return ones ^ visit(node.operand)
            return BINARY[type(node.op)](visit(node.left), visit(node.right))
        bits = visit(self.root)
        return bytes((bits >> k) & 1 for k in range(rows))


def split(table, position):
    """Delete one free dimension. The least significant assignment bit varies fastest."""
    block = 1 << position
    low = b"".join(table[start:start+block] for start in range(0, len(table), 2*block))
    high = b"".join(table[start+block:start+2*block] for start in range(0, len(table), 2*block))
    return low, high


def diagram(names, table, order):
    nodes = []
    unique = {}
    widths = Counter()

    @cache
    def build(free, values, depth):
        if values == bytes(len(values)):
            return 0
        if 0 not in values:
            return 1
        var = order[depth]
        pos = free.index(var)
        remaining = free[:pos] + free[pos+1:]
        low, high = split(values, pos)
        left = build(remaining, low, depth+1)
        if low == high:
            return left
        right = build(remaining, high, depth+1)
        key = (var, left, right)
        if key not in unique:
            identifier = len(nodes) + 2
            unique[key] = identifier
            widths[var] += 1
            nodes.append(dict(id=identifier, variable=var, low=left, high=right))
        return unique[key]

    root = build(tuple(names), table, 0)
    levels = [widths[v] for v in order]
    return dict(order=list(order), root=root, nodes=nodes, size=len(nodes), widths=levels,
                peak=max(levels, default=0))


def spectrum(names, table, required_prefix=()):
    """DP over prefix subsets. Each cost bin stores count and a witnessing prefix."""
    n = len(names)
    full = (1 << n) - 1
    residuals = {0: {table}}
    bins = {0: {(0, 0): (1, ())}}
    for mask in range(full):
        if mask not in bins:
            continue
        free = [i for i in range(n) if not mask & (1 << i)]
        for pos, var in enumerate(free):
            depth = mask.bit_count()
            if depth < len(required_prefix) and names[var] != required_prefix[depth]:
                continue
            child = mask | (1 << var)
            need_residuals = child not in residuals
            children = set()
            width = 0
            for item in residuals[mask]:
                low, high = split(item, pos)
                width += low != high
                if need_residuals:
                    children.update((low, high))
            if need_residuals:
                residuals[child] = children
            dest = bins.setdefault(child, {})
            for (cost, peak), (count, prefix) in bins[mask].items():
                key = (cost + width, max(peak, width))
                witness = prefix + (names[var],)
                old_count, old_witness = dest.get(key, (0, witness))
                dest[key] = old_count + count, min(old_witness, witness)
        del residuals[mask], bins[mask]
    return [dict(size=size, peak=peak, orders=count, example=list(order))
            for (size, peak), (count, order) in sorted(bins[full].items())]


def comparison(first, second):
    names = sorted(set(first.names) | set(second.names))
    left, right = first.truth(names), second.truth(names)
    mismatches = [i for i, (a, b) in enumerate(zip(left, right)) if a != b]
    witness = None
    if mismatches:
        i = mismatches[0]
        witness = dict(assignment={v: (i >> j) & 1 for j, v in enumerate(names)},
                       expression=left[i], compare=right[i])
    return dict(variables=names, differing_assignments=len(mismatches), rows=len(left),
                equivalent=not mismatches, witness=witness)


def analyze(case):
    if not isinstance(case, dict) or "expression" not in case or case.keys() - {"expression","order","compare","prefix"}:
        raise ValueError("expected an object with expression and optional order, compare and prefix")
    formula = Formula(case["expression"])
    names = formula.names
    prefix = case.get("prefix", [])
    if not isinstance(prefix, list) or not all(isinstance(v, str) and v in names for v in prefix):
        raise ValueError("prefix must list expression variables")
    if len(set(prefix)) != len(prefix):
        raise ValueError("prefix contains a repeated variable")
    chosen = case.get("order", prefix + [v for v in names if v not in prefix])
    if not isinstance(chosen, list) or not all(isinstance(v, str) for v in chosen) or sorted(chosen) != names:
        raise ValueError("order must list every expression variable exactly once")
    if chosen[:len(prefix)] != prefix:
        raise ValueError("selected order must start with prefix")
    table = formula.truth(names)
    outcome = comparison(formula, Formula(case["compare"])) if "compare" in case else None
    bins = spectrum(names, table, prefix)
    cheapest = bins[0]
    narrowest = min(bins, key=lambda b: (b["peak"], b["size"]))
    dearest = max(bins, key=lambda b: (b["size"], b["peak"]))
    report = dict(expression=case["expression"], variables=names, total_orders=sum(b["orders"] for b in bins),
                  joint_spectrum=bins, selected=diagram(names, table, chosen))
    for label, bucket, objective in (("minimum_size", cheapest, "size"), ("minimum_peak", narrowest, "peak"),
                                      ("maximum_size", dearest, "size")):
        report[label] = diagram(names, table, bucket["example"])
        report[label]["attaining_orders"] = sum(b["orders"] for b in bins if b[objective] == bucket[objective])
    if prefix:
        report["required_prefix"] = prefix
    if outcome is not None:
        report.update(compare=case["compare"], comparison=outcome)
    return report


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path, help="JSON object with expression, optional order and comparison")
    args = parser.parse_args()
    try:
        case = json.loads(args.case.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
        report = analyze(case)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"boolean-cofactor: {exc}\n")
    json.dump(report, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
