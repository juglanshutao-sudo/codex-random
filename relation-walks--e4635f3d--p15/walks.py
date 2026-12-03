#!/usr/bin/env python3
"""Relation Walks · query a source catalogue and replay its signed evidence."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from catalogue import Graph, diff_report, issue, read_result, replay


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
        if sources:
            record = graph.edges[step["edge"]] if graph is not None else step
            if graph is None and "source" not in record:
                print("      来源未随旧证书保存")
            else:
                print("      " + (record.get("source") or "未录入来源"))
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
    d.add_argument("--before-graph", help="verify and recover sources from the earlier archive")
    d.add_argument("--after-graph", help="verify and recover sources from the later archive")
    d.add_argument("--report-json", action="store_true", help="include snapshots, query and evidence coverage")
    for p in (q, r, d):
        p.add_argument("--json", action="store_true", help="machine-readable stdout")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "diff":
            report = diff_report(load(args.before), load(args.after),
                                 Graph(load(args.before_graph)) if args.before_graph else None,
                                 Graph(load(args.after_graph)) if args.after_graph else None)
            changes = report["changes"]
            if args.json or args.report_json:
                print(json.dumps(report if args.report_json else changes, indent=2, ensure_ascii=False))
            else:
                print(f"起点 {report['start']}  /  表达式 {report['expression']}")
                print("目录快照 " + ("相同" if report["same_graph"] else "不同"))
                print(f"  before {report['before_graph_sha256']}\n  after  {report['after_graph_sha256']}")
                if not report["witness_sources_compared"]:
                    print("旧证书缺少来源字段；可用 --before-graph 或 --after-graph 指定原快照以核对出处。")
                counts = report["counts"]
                print(f"端点新增 {counts['added']} · 移除 {counts['removed']} · 已有端点的记录更正 {counts['changed']}")
                for change in changes:
                    reasons = " · " + ", ".join(change["reasons"]) if change["reasons"] else ""
                    print(f"{change['change']}  {change['node']}{reasons}")
                    for side in ("before", "after"):
                        if change[side] is not None:
                            print(side)
                            show(change[side], sources=True)
                edits = report["catalogue_edits"]
                if edits is not None:
                    print(f"目录记录更正 {len(edits)}")
                    for edit in edits:
                        print(f"  {edit['section']} [{edit['id']}] {edit['change']}")
                        for field, values in edit["fields"].items():
                            sides = [json.dumps(values[s], ensure_ascii=False) if s in values else "〈缺字段〉"
                                     for s in ("before", "after")]
                            print(f"    {field}: {sides[0]} → {sides[1]}")
                        for side in ("before", "after"):
                            used = ", ".join(edit[side + "_hits"]) or "无"
                            print(f"    {side} 经过此记录的见证端点：{used}")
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
