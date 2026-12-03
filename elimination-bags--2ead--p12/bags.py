#!/usr/bin/env python3
"""Elimination Bags • inspect elimination orders and verify PACE certificates."""
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from certificate import verify
from decisions import display, explain
from elimination import decomposition, exact_trace, trace
from formats import parse_graph

REPLAY_LIMIT = 100


def read(path):
    return sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")


def write_certificate(path, td, source):
    target = Path(path)
    if source != "-" and target.exists() and os.path.samefile(target, source):
        raise ValueError("certificate output must differ from graph input")
    tmp = None
    try:
        with NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(td)
        tmp.replace(target)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def parse_order(value):
    sequence = value.replace(",", " ").split()
    if any(not v.isascii() or not v.isdecimal() for v in sequence):
        raise ValueError("--order must be a list of vertex numbers")
    return list(map(int, sequence))


def input_graph(path):
    graph = parse_graph(read(path))
    if graph.n > REPLAY_LIMIT:
        raise ValueError(f"replay and min-fill support at most {REPLAY_LIMIT} vertices")
    return graph


def solve(args):
    graph = input_graph(args.graph)
    if args.method == "given" and args.order is None:
        raise ValueError("--method given requires --order")
    runs = {}
    if args.order is not None:
        runs["given"] = trace(graph, parse_order(args.order))
    runs["min-fill"] = trace(graph)
    if args.method == "exact":
        runs["exact"] = exact_trace(graph)
    td = decomposition(graph, runs[args.method])
    checked = verify(graph, td)
    if args.td:
        write_certificate(args.td, td, args.graph)
    if args.format == "td":
        sys.stdout.write(td)
    elif args.format == "json":
        print(json.dumps({"vertices": graph.n, "edge_records": len(graph.records),
                          "method": args.method, "runs": runs,
                          "certificate": checked}, indent=2))
    else:
        print(f"顶点 {graph.n}  ·  输入边记录 {len(graph.records)}")
        labels = {"exact": "精确树宽", "given": "自选序上界", "min-fill": "最少填边上界"}
        for name, run in runs.items():
            print(f"\n{labels[name]} {run['width']}   消元顺序 {' '.join(map(str, run['order']))}")
            print("步   消去   当前袋   新填边   本步宽度   峰值")
            for s in run["steps"]:
                bag = "{" + ",".join(map(str, s["bag"])) + "}"
                fill = " ".join(f"{u}–{v}" for u, v in s["fill"]) or "∅"
                print(f"{s['step']:2}   {s['vertex']:3}    {bag}   {fill}   {s['degree']}   {s['peak_width']}")
        print(f"\n已校验 {args.method} 证书，袋数 {checked['bags']}，宽度 {checked['width']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("solve", help="回放顺序、比较宽度、导出分解")
    p.add_argument("graph", help="PACE .gr 文件，或 - 读标准输入")
    p.add_argument("--method", choices=["exact", "min-fill", "given"], default="exact",
                   help="选择用于导出的次序，默认 exact（每个连通分量至多 16 点）")
    p.add_argument("--order", help="完整的顶点排列，以空格或逗号分隔")
    p.add_argument("--td", metavar="FILE", help="把选中分解以 PACE 格式写入 FILE")
    p.add_argument("--format", choices=["text", "json", "td"], default="text")
    p = commands.add_parser("explain", help="定位顺序首次失去全局最优的决策，比较可选续序")
    p.add_argument("graph")
    p.add_argument("--order", help="给定前缀或完整次序；省略时检查最少填边法")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p = commands.add_parser("check", help="独立检查给定树分解")
    p.add_argument("graph")
    p.add_argument("td")
    args = parser.parse_args(argv)
    try:
        if args.command == "solve":
            solve(args)
        elif args.command == "explain":
            prefix = None if args.order is None else parse_order(args.order)
            report = explain(input_graph(args.graph), prefix)
            if args.format == "json":
                print(json.dumps(report, indent=2))
            else:
                display(report)
        else:
            if args.graph == args.td == "-":
                raise ValueError("only one input can use standard input")
            print(json.dumps(verify(parse_graph(read(args.graph)), read(args.td))))
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
