#!/usr/bin/env python3
"""Audit a Palette Pact JSON result by independent finite enumeration."""
import argparse
from decimal import Decimal as D, DecimalException, localcontext
import json
import math
from pathlib import Path
import sys

# Only input normalization is shared with the optimizer.
from palette import load_theme, no_duplicates, require
from evidence.exhaustive import lum, exhaustive


class BudgetExceeded(Exception):
    pass


def partition(names, edges):
    groups = [{n} for n in names]
    for e in edges:
        if e.minimum == 1:
            continue
        related = [g for g in groups if e.a in g or e.b in g]
        if len(related) > 1:
            related[0].update(related[1])
            groups.remove(related[1])
    return groups


def check_mapping(m, tokens):
    require(isinstance(m, dict) and m.keys() == tokens.keys(), "incomplete or extra token")
    require(all(c in tokens[n].domain for n, c in m.items()), "color outside its effective domain")


def ratio(a, b):
    with localcontext() as ctx:
        ctx.prec = 65
        lo, hi = sorted((lum(a), lum(b)))
        return (hi+D(".05")) / (lo+D(".05"))


def check_decimal(value, target):
    require(type(value) is str, "reported ratio must be a decimal string")
    number = D(value)
    require(number.is_finite() and 1 <= number <= 21
            and abs(number - target) < D("1e-42"), "incorrect edge contrast")


def audit(tokens, edges, result, limit):
    require(isinstance(result, dict), "expected JSON result object")
    require(result.get("scope") == "finite-opaque-srgb", "unexpected problem scope")
    status = result.get("status")
    by_id = {e.id: e for e in edges}
    if status == "optimal":
        mapping = result.get("colors")
        check_mapping(mapping, tokens)
        rows = result.get("edges")
        require(isinstance(rows, list) and len(rows) == len(edges), "incorrect edge evidence length")
        for e, row in zip(edges, rows):
            require(isinstance(row, dict) and (row.get("id"), row.get("a"), row.get("b"))
                    == (e.id, e.a, e.b), "edge identity mismatch")
            require(row.get("required") == str(e.minimum), "incorrect threshold")
            before = ratio(tokens[e.a].original, tokens[e.b].original)
            after = ratio(mapping[e.a], mapping[e.b])
            check_decimal(row.get("before"), before)
            check_decimal(row.get("after"), after)
            require(row.get("pass") is True and after >= e.minimum, "constraint fails")
        active = edges
        names = set(tokens)
    elif status == "infeasible":
        ids = result.get("conflict")
        require(isinstance(ids, list) and ids and all(isinstance(i,str) and i in by_id for i in ids)
                and len(ids) == len(set(ids)), "invalid conflict edge list")
        active = [by_id[i] for i in ids]
        names = {n for e in active for n in (e.a, e.b)}
        witnesses = result.get("deletion_witnesses")
        require(isinstance(witnesses, dict) and set(witnesses) == set(ids), "missing or extra witness")
        for omit, mapping in witnesses.items():
            check_mapping(mapping, tokens)
            for e in active:
                passed = ratio(mapping[e.a], mapping[e.b]) >= e.minimum
                require(passed == (e.id != omit), f"incorrect deletion witness for {omit}")
    else:
        raise ValueError("unknown solver status")

    groups = partition(names, active)
    work = sum(math.prod(len(tokens[n].domain) for n in group) for group in groups)
    if work > limit:
        raise BudgetExceeded(f"independent enumeration requires {work} assignments (limit {limit})")
    expected_colors = {}
    expected_cost = 0
    infeasible = False
    for group in groups:
        # Exhaustive oracle uses a fresh cost function and Cartesian product, no pruning.
        sample = {"tokens": {n: {"original": tokens[n].original, "weight": tokens[n].weight,
                                 "candidates": list(tokens[n].domain)} for n in group},
                  "edges": [{"a": e.a, "b": e.b, "min": str(e.minimum)} for e in active
                            if e.a in group and e.b in group]}
        # Locked input has a singleton normalized domain including its original.
        expected = exhaustive(sample)
        if expected["colors"] is None:
            infeasible = True
        else:
            expected_colors.update(expected["colors"])
            expected_cost += expected["cost"]
    require(infeasible == (status == "infeasible"), "feasibility claim disproved")
    if status == "optimal":
        require(type(result.get("cost")) is int and result["cost"] == expected_cost,
                "cost differs from independent optimum")
        require(result["colors"] == expected_colors, "palette differs from canonical optimum")
    return {"verified": status, "enumerated_assignments": work, "components": len(groups)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("theme")
    parser.add_argument("result", help="result JSON file")
    parser.add_argument("--limit", type=int, default=200000,
                        help="maximum component assignments to enumerate (default 200000)")
    args = parser.parse_args()
    try:
        require(args.limit > 0, "--limit must be positive")
        tokens, edges = load_theme(args.theme)
        result = json.loads(Path(args.result).read_text(encoding="utf-8"), object_pairs_hook=no_duplicates)
        print(json.dumps(audit(tokens, edges, result, args.limit)))
    except BudgetExceeded as exc:
        print(f"unverified: {exc}", file=sys.stderr)
        return 3
    except (OSError, ValueError, UnicodeError, DecimalException, RecursionError) as exc:
        print(f"invalid: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
