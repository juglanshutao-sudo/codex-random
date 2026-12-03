#!/usr/bin/env python3
"""Relation Walks · query a source catalogue and replay its signed evidence."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from catalogue import Graph, compare, issue, read_result, replay


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    except (ValueError, OSError) as error:
        raise ValueError(f"{path}: {error}") from error


def save(path, data, sources):
    target = Path(path)
    if target.resolve() in {Path(p).resolve() for p in sources}:
        raise ValueError("output would replace an input; choose a separate file")
    raw = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        temp.write_text(raw, encoding="utf-8")
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


def show(hit, graph=None, sources=False):
    print(f"  {hit['name']} [{hit['node']}]  ·  {hit['length']} 步")
    for step in hit["steps"]:
        print(f"    {step['from']}  -- {step['direction']}{step['label']} [{step['edge']}] -->  {step['to']}")
        if sources and graph is not None:
            print("      " + graph.edges[step["edge"]].get("source", "未录入来源"))
    if not hit["steps"]:
        print("    起点即命中")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    q = commands.add_parser("query", help="find shortest signed witnesses")
    q.add_argument("graph")
    q.add_argument("start")
    q.add_argument("expression")
    q.add_argument("-o", "--output", help="save a replayable JSON result")
    r = commands.add_parser("replay", help="check result against matching graph")
    r.add_argument("graph")
    r.add_argument("result")
    r.add_argument("--audit", action="store_true", help="independently verify completeness and minimality")
    r.add_argument("--sources", action="store_true", help="print the source of every edge")
    d = commands.add_parser("diff", help="compare two recorded results of the same query")
    d.add_argument("before")
    d.add_argument("after")
    for p in (q, r, d):
        p.add_argument("--json", action="store_true", help="machine-readable stdout")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "diff":
            changes = compare(load(args.before), load(args.after))
            if args.json:
                print(json.dumps(changes, indent=2, ensure_ascii=False))
            else:
                print(f"变更端点 {len(changes)}")
                for change in changes:
                    print(f"{change['change']}  {change['node']}")
                    for side in ("before", "after"):
                        if change[side] is not None:
                            print(side)
                            show(change[side])
            return 0
        graph = Graph(load(args.graph))
        if args.cmd == "query":
            result = issue(graph, args.start, args.expression)
            if args.output:
                save(args.output, result, [args.graph])
        else:
            result = read_result(load(args.result))
            count = replay(graph, result, args.audit)
            if args.json:
                print(json.dumps({"replayed": count, "matrix_audited": args.audit, "graph_sha256": graph.digest}))
                return 0
            print(f"复播通过 {count} 个见证" + (" · 矩阵已核实全部端点及最短步数" if args.audit else ""))
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(f"{result['start']}  /  {result['expression']}  /  {len(result['hits'])} 个端点")
            for hit in result["hits"]:
                show(hit, graph, getattr(args, "sources", False))
        return 0
    except (ValueError, OSError, RecursionError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
