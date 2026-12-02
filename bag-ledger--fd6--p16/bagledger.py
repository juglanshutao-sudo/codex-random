#!/usr/bin/env python3
"""Explore a typed relational algebra workbook."""
import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from ledger import LedgerError, bag_difference, check_row, evaluate, explain, fail, inspect, plan, workbook


def decimal_count(value):
    try:
        return str(value)
    except ValueError:
        # Decimal(int) is exact regardless of context precision. Preserve Python's
        # configured conversion ceiling for all input, including subsequent jobs.
        return format(Decimal(value), "f")


def compact_exact(value):
    """Serialize a result containing large computed integers as JSON numbers."""
    if type(value) is int:
        return decimal_count(value)
    if isinstance(value, dict):
        return "{" + ",".join(json.dumps(k) + ":" + compact_exact(v) for k, v in value.items()) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(compact_exact(v) for v in value) + "]"
    return json.dumps(value)


def json_result(value):
    try:
        return json.dumps(value, indent=2)
    except ValueError:
        return compact_exact(value)


def no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise LedgerError(f"JSON object repeats key {key!r}")
        out[key] = value
    return out


def rows_for(node):
    return [dict(row=list(row), count=n) for row, n in sorted(node.rows.items())]


def report(node, groups):
    result = inspect(node)
    if groups:
        def attach(desc, branch):
            desc["groups"] = rows_for(branch)
            for dest, src in zip(desc["children"], branch.children):
                attach(dest, src)
        attach(result, node)
    return result


def render_tree(branch, depth=0):
    prefix = "  " * depth
    schema = ", ".join(f"{c} {t}" for c, t in branch["schema"])
    print(f"{prefix}{branch['path']}  {branch['op']}  |  {decimal_count(branch['total'])} copies / "
          f"{branch['distinct']} groups  |  ({schema})")
    for item in branch.get("groups", ()):
        print(f"{prefix}  {decimal_count(item['count'])} × {json.dumps(item['row'])}")
    for child in branch["children"]:
        render_tree(child, depth + 1)


def render_why(branch, depth=0):
    prefix = "  " * depth
    detail = branch.get("rule", branch.get("table", ""))
    print(f"{prefix}{branch['path']} {json.dumps(branch['row'])} × {decimal_count(branch['count'])}  {detail}")
    for child in branch.get("inputs", ()):
        render_why(child, depth + 1)
    if branch.get("truncated"):
        print(prefix + "  … witness budget reached")


def compare_queries(actual, expected, target, args):
    evaluate(actual)
    evaluate(expected)
    result = bag_difference(actual, expected, args.difference_limit)
    if target is None and result["differences"]:
        target = result["differences"][0]["row"]
    if target is not None:
        result["why"] = dict(row=target, actual=explain(actual, target, args.why_limit),
                             expected=explain(expected, target, args.why_limit))
    if args.groups:
        result["plans"] = dict(actual=report(actual, True), expected=report(expected, True))
    if args.json:
        print(json_result(result))
    else:
        verdict = "equal" if result["equal"] else "different"
        print(f"{actual.path} against {expected.path}  |  {verdict} on this workbook")
        print(f"Differing groups {result['different_groups']}  |  "
              f"extra copies {decimal_count(result['extra_copies'])}  |  "
              f"missing copies {decimal_count(result['missing_copies'])}")
        for item in result["differences"]:
            print(f"{json.dumps(item['row'])}  actual {decimal_count(item['actual'])}  "
                  f"expected {decimal_count(item['expected'])}  delta {decimal_count(item['delta'])}")
        if result["omitted_groups"]:
            print(f"{result['omitted_groups']} further differing groups omitted")
        if target is not None:
            for side in ("actual", "expected"):
                print(f"\n{side.capitalize()} explanation")
                render_why(result["why"][side])
        if args.groups:
            for desc in result["plans"].values():
                print()
                render_tree(desc)
    return 0 if result["equal"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Example: python3 bagledger.py examples/transit.json --query zone_load --why '[\"North\"]'")
    parser.add_argument("workbook", help="JSON workbook with named tables and queries, or - for stdin")
    parser.add_argument("-q", "--query", help="query name; optional for a single-query workbook")
    parser.add_argument("--against", metavar="EXPECTED", help="compare result counts with another named query; exit 1 for differences")
    parser.add_argument("--difference-limit", type=int, default=10, metavar="N",
                        help="maximum differing tuples shown (default 10); totals cover all differences")
    parser.add_argument("--list", action="store_true", help="list named queries")
    parser.add_argument("--check", action="store_true", help="check query schema without evaluating the plan")
    parser.add_argument("--json", action="store_true", help="emit structured JSON")
    parser.add_argument("--groups", action="store_true", help="include each node's distinct rows and counts")
    parser.add_argument("--why", help="explain the multiplicity of one result tuple, supplied as JSON")
    parser.add_argument("--why-limit", type=int, default=64, help="maximum witness nodes (default 64)")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.read() if args.workbook == "-" else Path(args.workbook).read_text(encoding="utf-8")
        catalog, queries = workbook(json.loads(raw, object_pairs_hook=no_duplicates))
        if args.why_limit < 1:
            fail("--why-limit", "must be positive")
        if args.difference_limit < 1:
            fail("--difference-limit", "must be positive")
        if args.list and args.against is not None:
            fail("--list", "choose either query listing or query comparison")
        if args.list:
            print(json.dumps(list(queries)) if args.json else "\n".join(queries))
            return 0
        query = args.query
        if query is None and len(queries) == 1:
            query = next(iter(queries))
        if query not in queries:
            fail("--query", f"choose one of {', '.join(queries) or '(none)'}")
        root = plan(queries[query], catalog, query)
        expected = None
        if args.against is not None:
            if args.against not in queries:
                fail("--against", f"choose one of {', '.join(queries) or '(none)'}")
            expected = plan(queries[args.against], catalog, args.against)
            if root.schema != expected.schema:
                fail("--against", f"ordered schemas must match: {query} {root.schema}, "
                     f"{args.against} {expected.schema}")
        if args.check:
            if args.why is not None or args.groups:
                fail("--check", "witnesses and groups require evaluation")
            checked = dict(query=query, schema=root.schema)
            names = query
            if expected is not None:
                checked["against"] = args.against
                names = f"{query} and {args.against}"
            print(json.dumps(checked) if args.json else f"{names} checked with schema {root.schema}")
            return 0
        target = check_row(json.loads(args.why), root.schema, "--why") if args.why is not None else None
        if expected is not None:
            return compare_queries(root, expected, target, args)
        evaluate(root)
        result = dict(query=query, schema=root.schema, groups=rows_for(root), plan=report(root, args.groups))
        if target is not None:
            result["why"] = explain(root, target, args.why_limit)
        if args.json:
            print(json_result(result))
        else:
            print(f"{query}  |  result multiplicities")
            for item in result["groups"]:
                print(f"{decimal_count(item['count']):>8} × {json.dumps(item['row'])}")
            print("\nLogical plan")
            render_tree(result["plan"])
            if "why" in result:
                print("\nTuple explanation")
                render_why(result["why"])
        return 0
    except (ValueError, OSError, RecursionError) as error:
        print(f"bagledger: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
