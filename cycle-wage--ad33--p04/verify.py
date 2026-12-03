"""Standalone linear certificate verification. Imports no solver or baseline."""
import argparse
import json
from math import gcd
from time import perf_counter_ns
from graph_io import configure_cli_integers, fields, graph_from_json, read_json


def check(graph, cert):
    start = perf_counter_ns()
    if not isinstance(cert, dict):
        raise ValueError("证书必须是对象")
    if cert.get("status") == "acyclic":
        fields(cert, ("status", "order"))
        order = cert["order"]
        if (not isinstance(order, list) or len(order) != graph.n
                or any(type(u) is not int or not 0 <= u < graph.n for u in order)
                or len(set(order)) != graph.n):
            raise ValueError("拓扑序必须包含每个顶点一次")
        rank = {u: i for i, u in enumerate(order)}
        for e in graph.edges:
            if rank[e.u] >= rank[e.v]:
                raise ValueError(f"边 {e.id!r} 违反拓扑序")
        return dict(valid=True, status="acyclic", edges_checked=len(graph.edges),
                    verify_ns=perf_counter_ns() - start)
    if cert.get("status") != "optimal":
        raise ValueError("未知证书状态")
    fields(cert, ("status", "mean", "cycle", "potential", "slack", "min_slack"))
    mean = cert["mean"]
    if not isinstance(mean, list) or len(mean) != 2 or any(type(x) is not int for x in mean):
        raise ValueError("mean 应给出两个整数")
    a, b = mean
    if b <= 0 or gcd(a, b) != 1:
        raise ValueError("mean 必须约分且分母为正")
    h = cert["potential"]
    if not isinstance(h, list) or len(h) != graph.n or any(type(x) is not int for x in h):
        raise ValueError("每个顶点均需一个整数势值")
    edges = {e.id: e for e in graph.edges}
    slack = cert["slack"]
    if not isinstance(slack, dict) or slack.keys() != edges.keys():
        raise ValueError("约化成本必须覆盖每条原图边")
    for e in graph.edges:
        expected = b * e.w - a + h[e.u] - h[e.v]
        if expected < 0:
            raise ValueError(f"边 {e.id!r} 的约化成本为负数 {expected}")
        if type(slack[e.id]) is not int or slack[e.id] != expected:
            raise ValueError(f"边 {e.id!r} 的约化成本与证书不符")
    seq = cert["cycle"]
    if not isinstance(seq, list) or not seq or any(type(i) is not str or i not in edges for i in seq):
        raise ValueError("环必须给出非空、已知的边 ID 序列")
    if type(cert["min_slack"]) is not int or cert["min_slack"] != min(slack.values()):
        raise ValueError("最小约化成本不符")
    cycle = [edges[i] for i in seq]
    if any(e.u != cycle[i - 1].v for i, e in enumerate(cycle)):
        raise ValueError("环首尾或相邻端点不闭合")
    if len({e.u for e in cycle}) != len(cycle):
        raise ValueError("环中出现重复顶点")
    total = sum(e.w for e in cycle)
    if b * total != a * len(cycle):
        raise ValueError("回放环的实际均值与所报值不等")
    return dict(valid=True, status="optimal", mean=mean, length=len(cycle), weight=total,
                edges_checked=len(edges), verify_ns=perf_counter_ns() - start)


def main():
    parser = argparse.ArgumentParser(description="独立逐边核验环与势函数或拓扑序")
    parser.add_argument("graph")
    parser.add_argument("certificate")
    args = parser.parse_args()
    configure_cli_integers()
    try:
        result = check(graph_from_json(read_json(args.graph)), read_json(args.certificate))
    except (ValueError, OSError) as exc:
        parser.exit(1, json.dumps(dict(valid=False, error=str(exc)), ensure_ascii=False) + "\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
