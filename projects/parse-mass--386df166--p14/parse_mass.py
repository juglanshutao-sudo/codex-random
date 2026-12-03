"""Inside–outside inference for a strict binary/lexical PCFG."""
import argparse
import json
import math
import sys
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

ZERO = -math.inf


def logadd(a, b):
    if a == ZERO or b == ZERO:
        return max(a, b)
    return max(a, b) + math.log1p(math.exp(-abs(a - b)))


def add(cell, key, weight):
    cell[key] = logadd(cell.get(key, ZERO), weight)


@dataclass(frozen=True)
class Rule:
    id: str
    lhs: str
    rhs: tuple
    token: str | None
    logp: float


def nonempty(value):
    return isinstance(value, str) and bool(value)


def validate(spec):
    if not isinstance(spec, dict) or set(spec) != {"start", "tokens", "rules"}:
        raise ValueError("expected exactly start, tokens and rules")
    tokens, start, rows = spec["tokens"], spec["start"], spec["rules"]
    if not isinstance(tokens, list) or not all(nonempty(x) for x in tokens):
        raise ValueError("tokens must be an array of nonempty strings")
    if not nonempty(start) or not isinstance(rows, list) or not rows:
        raise ValueError("expected a start symbol and a nonempty rule list")
    rules, ids, totals = [], set(), defaultdict(Decimal)
    for index, row in enumerate(rows):
        loc = f"rules[{index}]"
        if not isinstance(row, dict) or set(row) not in (
            {"id", "lhs", "p", "token"}, {"id", "lhs", "p", "rhs"}
        ):
            raise ValueError(f"{loc}: expected id, lhs, p and either token or rhs")
        rid, lhs = row["id"], row["lhs"]
        if not nonempty(rid) or rid in ids or not nonempty(lhs):
            raise ValueError(f"{loc}: ids must be unique, id and lhs must be nonempty strings")
        try:
            p = Decimal(str(row["p"]))
        except InvalidOperation as exc:
            raise ValueError(f"{loc}: expected a decimal probability") from exc
        if not p.is_finite() or not 0 <= p <= 1:
            raise ValueError(f"{loc}: probability must be finite and in [0,1]")
        rhs, token = row.get("rhs", []), row.get("token")
        if "rhs" in row:
            if not isinstance(rhs, list) or len(rhs) != 2 or not all(nonempty(x) for x in rhs):
                raise ValueError(f"{loc}: rhs must contain two nonterminal names")
        elif not nonempty(token):
            raise ValueError(f"{loc}: token must be a nonempty string")
        rules.append(Rule(rid, lhs, tuple(rhs), token, float(p.ln()) if p else ZERO))
        totals[lhs] += p
        ids.add(rid)
    if start not in totals or any(x not in totals for rule in rules for x in rule.rhs):
        raise ValueError("start and every binary child must have productions")
    for lhs, total in totals.items():
        if abs(total - 1) > Decimal("1e-12"):
            raise ValueError(f"production probabilities for {lhs} sum to {total}")
    return tokens, start, rules


def analyze(spec):
    tokens, start, rules = validate(spec)
    n = len(tokens)
    by_token, binary = defaultdict(list), []
    for rule in rules:
        if rule.logp != ZERO:
            if rule.token is None:
                binary.append(rule)
            else:
                by_token[rule.token].append(rule)
    inside = {}
    for i, token in enumerate(tokens):
        cell = inside[i, i + 1] = {}
        for rule in by_token[token]:
            add(cell, rule.lhs, rule.logp)

    def edges(i, j):
        for k in range(i + 1, j):
            left, right = inside[i, k], inside[k, j]
            if left and right:
                for rule in binary:
                    b, c = rule.rhs
                    if b in left and c in right:
                        yield k, rule, left[b], right[c]

    for width in range(2, n + 1):
        for i in range(n - width + 1):
            j = i + width
            cell = inside[i, j] = {}
            for _, rule, left, right in edges(i, j):
                add(cell, rule.lhs, rule.logp + left + right)

    z = inside.get((0, n), {}).get(start, ZERO)
    if z == ZERO:
        return {"status": "unparseable", "tokens": tokens, "partition": 0.0,
                "log_partition": None, "spans": None, "rules": None}
    outside = defaultdict(dict)
    outside[0, n][start] = 0.0
    counts = {}
    for width in range(n, 1, -1):
        for i in range(n - width + 1):
            j = i + width
            parent = outside.get((i, j))
            if not parent:
                continue
            for k, rule, left, right in edges(i, j):
                if rule.lhs in parent:
                    base = parent[rule.lhs] + rule.logp
                    b, c = rule.rhs
                    add(outside[i, k], b, base + right)
                    add(outside[k, j], c, base + left)
                    add(counts, rule.id, base + left + right - z)
    for i, token in enumerate(tokens):
        parent = outside.get((i, i + 1), {})
        for rule in by_token[token]:
            if rule.lhs in parent:
                add(counts, rule.id, parent[rule.lhs] + rule.logp - z)
    spans = []
    for (i, j), cell in sorted(outside.items()):
        for lhs, out in sorted(cell.items()):
            inn = inside[i, j][lhs]
            logpost = min(0.0, inn + out - z)
            spans.append({"i": i, "j": j, "label": lhs, "log_inside": inn, "log_outside": out,
                          "posterior": math.exp(logpost), "log_posterior": logpost})
    expected = []
    for rule in rules:
        value = counts.get(rule.id, ZERO)
        expected.append({"id": rule.id, "expected": math.exp(value),
                         "log_expected": None if value == ZERO else value})
    return {"status": "ok", "tokens": tokens, "partition": math.exp(z), "log_partition": z,
            "spans": spans, "rules": expected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="UTF-8 JSON request, or - for stdin")
    args = parser.parse_args()
    try:
        if args.input == "-":
            spec = json.load(sys.stdin, parse_float=Decimal)
        else:
            with open(args.input, encoding="utf-8") as source:
                spec = json.load(source, parse_float=Decimal)
        result = analyze(spec)
    except (ValueError, OSError, ArithmeticError) as exc:
        print(f"parse-mass: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
