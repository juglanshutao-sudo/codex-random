#!/usr/bin/env python3
"""Explore a typed relational algebra workbook."""
import argparse
import json
import sys
from pathlib import Path

from ledger import LedgerError, check_row, evaluate, explain, fail, inspect, plan, workbook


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
    print(f"{prefix}{branch['path']}  {branch['op']}  |  {branch['total']} copies / "
          f"{branch['distinct']} groups  |  ({schema})")
    for item in branch.get("groups", ()):
        print(f"{prefix}  {item['count']} × {json.dumps(item['row'])}")
    for child in branch["children"]:
        render_tree(child, depth + 1)


def render_why(branch, depth=0):
    prefix = "  " * depth
    detail = branch.get("rule", branch.get("table", ""))
    print(f"{prefix}{branch['path']} {json.dumps(branch['row'])} × {branch['count']}  {detail}")
    for child in branch.get("inputs", ()):
        render_why(child, depth + 1)
    if branch.get("truncated"):
        print(prefix + "  … witness budget reached")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Example: python3 bagledger.py examples/transit.json --query zone_load --why '[\"North\"]'")
    parser.add_argument("workbook", help="JSON workbook with named tables and queries, or - for stdin")
    parser.add_argument("-q", "--query", help="query name; optional for a single-query workbook")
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
        if args.list:
            print(json.dumps(list(queries)) if args.json else "\n".join(queries))
            return 0
        query = args.query
        if query is None and len(queries) == 1:
            query = next(iter(queries))
        if query not in queries:
            fail("--query", f"choose one of {', '.join(queries) or '(none)'}")
        root = plan(queries[query], catalog, query)
        if args.check:
            if args.why is not None or args.groups:
                fail("--check", "witnesses and groups require evaluation")
            print(json.dumps(dict(query=query, schema=root.schema)) if args.json
                  else f"{query} checks with schema {root.schema}")
            return 0
        target = check_row(json.loads(args.why), root.schema, "--why") if args.why is not None else None
        evaluate(root)
        result = dict(query=query, schema=root.schema, groups=rows_for(root), plan=report(root, args.groups))
        if target is not None:
            result["why"] = explain(root, target, args.why_limit)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"{query}  |  result multiplicities")
            for item in result["groups"]:
                print(f"{item['count']:>8} × {json.dumps(item['row'])}")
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
