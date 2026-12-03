#!/usr/bin/env python3
"""离线区间序证书编译台。模型、证书及结果均为 UTF-8 JSON。"""
import argparse
import json
import os
import sys
import tempfile
from collections import deque
from pathlib import Path

from check import Rejected, check
from compiler import compile_graph
from graphio import emit, graph_from, load_json


def shortest_path(graph, names, source, target):
    """Breadth first search; neighbors follow declaration order to break ties."""
    parent = {source: None}
    queue = deque([source])
    while queue:
        node = queue.popleft()
        if node == target:
            path = []
            while node is not None:
                path.append(names[node])
                node = parent[node]
            return path[::-1]
        for child in graph[node]:
            if child not in parent:
                parent[child] = node
                queue.append(child)
    return None


def query(model, a, b):
    names, edges = graph_from(model)
    if a not in names or b not in names:
        raise ValueError("查询的两个事件都必须在模型内")
    cert = compile_graph(model)
    result = {"events": [a, b], "kind": cert["kind"]}
    if cert["kind"] == "cycle":
        return {**result, "relation": "undefined", "cycle": cert["cycle"]}
    if a == b:
        return {**result, "relation": "same-event"}
    if cert["kind"] == "intervals":
        x, y = cert["intervals"][a], cert["intervals"][b]
        result["intervals"] = [x, y]
        low, high = max(x[0], y[0]), min(x[1], y[1])
        if low <= high:
            return {**result, "relation": "overlap", "intersection": [low, high]}

    graph = adjacency(len(names), edges)
    i, j = names.index(a), names.index(b)
    for rel, start, stop in [("before", i, j), ("after", j, i)]:
        path = shortest_path(graph, names, start, stop)
        if path is not None:
            return {**result, "relation": rel, "direct_path": path}
    return {**result, "relation": "incomparable"}


def explain(model, cert):
    """Explain the supplied, independently checked certificate in terms of original input."""
    names, edges = graph_from(model)
    verified = check(model, cert)
    result = {"certificate": cert, "verification": verified}
    if cert["kind"] == "2+2":
        graph = adjacency(len(names), edges)
        index = {name: i for i, name in enumerate(names)}
        result["chain_paths"] = [
            {"chain": [a, b], "direct_path": shortest_path(graph, names, index[a], index[b])}
            for a, b in cert["chains"]
        ]
        first, second = cert["chains"]
        result["cross_incomparable"] = [[a, b] for a in first for b in second]
    elif cert["kind"] == "cycle":
        cycle = cert["cycle"]
        result["original_edges"] = list(zip(cycle, cycle[1:]))
    else:
        result["coordinates_used"] = sorted({tick for pair in cert["intervals"].values() for tick in pair})
    return result


def adjacency(size, edges):
    graph = [[] for _ in range(size)]
    for source, target in edges:
        graph[source].append(target)
    return graph


def reached_bits(graph, start):
    """Positive-length reachability, including start only if a cycle returns to it."""
    found = 0
    pending = list(graph[start])
    while pending:
        node = pending.pop()
        bit = 1 << node
        if not found & bit:
            found |= bit
            pending.extend(graph[node])
    return found


def bit_indices(mask):
    while mask:
        smallest = mask & -mask
        yield smallest.bit_length() - 1
        mask ^= smallest


def edge_delta(names, base_edges, a, b):
    """Relations gained by adjoining (a,b) to base_edges, for cyclic or acyclic graphs."""
    graph = adjacency(len(names), base_edges)
    from_a = reached_bits(graph, a)
    if from_a & (1 << b):
        return []
    reverse = adjacency(len(names), ((j, i) for i, j in base_edges))
    sources = reached_bits(reverse, a) | (1 << a)
    targets = reached_bits(graph, b) | (1 << b)
    added = []
    for i in bit_indices(sources):
        old = from_a if i == a else reached_bits(graph, i)
        for j in bit_indices(targets & ~old):
            added.append((names[i], names[j]))
    return sorted(added)


def edit(model, action, a, b):
    names, edges = graph_from(model)
    if a not in names or b not in names:
        raise ValueError("编辑的两个事件都必须在模型内")
    old = set(edges)
    pair = (names.index(a), names.index(b))
    adding = action == "add"
    changed = (pair not in old) if adding else (pair in old)
    before = compile_graph(model)
    if not changed:
        edited = {"events": names, "edges": [[names[i], names[j]] for i, j in edges]}
        return edited, {"edge_changed": False, "before": before, "after": before,
                        "reachability_added": [], "reachability_removed": []}

    new = old ^ {pair}
    edited = {"events": names, "edges": [[names[i], names[j]] for i, j in sorted(new)]}
    delta = edge_delta(names, old if adding else new, *pair)
    return edited, {"edge_changed": True, "before": before, "after": compile_graph(edited),
                    "reachability_added": delta if adding else [],
                    "reachability_removed": [] if adding else delta}


def save_model(model, destination):
    target = Path(destination)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as output:
        temp = Path(output.name)
    try:
        temp.write_text(json.dumps(model, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("compile", help="生成区间、四点障碍或原始边环证书")
    inspect = commands.add_parser("query", help="查询两个事件的先后或重叠")
    details = commands.add_parser("explain", help="把证书的关系还原为原始输入边，列出四点交叉不可比对")
    details.add_argument("--certificate", metavar="PATH", help="解释这份外来证书；默认解释编译结果")
    change = commands.add_parser("edit", help="试改一条直接约束，比较两次证书和可达关系")
    verify = commands.add_parser("verify", help="独立复核模型与外来证书（也可直接运行 check.py）")
    for sub in (build, inspect, change, verify, details):
        sub.add_argument("model", help="事件和先后边 JSON 文件")
    verify.add_argument("certificate", help="证书 JSON 文件")
    change.add_argument("action", choices=["add", "remove"])
    for sub in (inspect, change):
        sub.add_argument("a")
        sub.add_argument("b")
    change.add_argument("--save-model", metavar="PATH", help="保存编辑后的模型")
    args = parser.parse_args()
    try:
        model = load_json(args.model)
        if args.command == "compile":
            result = compile_graph(model)
        elif args.command == "explain":
            cert = load_json(args.certificate) if args.certificate else compile_graph(model)
            result = explain(model, cert)
        elif args.command == "verify":
            result = check(model, load_json(args.certificate))
        elif args.command == "query":
            result = query(model, args.a, args.b)
        else:
            edited, result = edit(model, args.action, args.a, args.b)
            if args.save_model:
                save_model(edited, args.save_model)
        emit(result)
    except Rejected as error:
        emit({"verified": False, "reason": str(error)})
        return 1
    except (OSError, ValueError) as error:
        print(f"错误：{error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
