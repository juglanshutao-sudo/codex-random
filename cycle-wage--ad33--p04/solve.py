"""Compute minimum mean cycle certificates for directed integer multigraphs."""
import argparse
import json
import sys
from time import perf_counter_ns
from graph_io import configure_cli_integers, graph_from_json, read_json
from karp import component_mean


def components(graph):
    """Iterative Kosaraju, returning vertex lists in topological order."""
    out = [[] for _ in range(graph.n)]
    back = [[] for _ in range(graph.n)]
    for _, u, v, _ in graph.edges:
        out[u].append(v)
        back[v].append(u)
    seen = set()
    finish = []
    for root in range(graph.n):
        if root in seen:
            continue
        seen.add(root)
        stack = [(root, iter(out[root]))]
        while stack:
            u, children = stack[-1]
            v = next(children, None)
            if v is None:
                finish.append(u)
                stack.pop()
            elif v not in seen:
                seen.add(v)
                stack.append((v, iter(out[v])))
    index = [-1] * graph.n
    groups = []
    for root in reversed(finish):
        if index[root] != -1:
            continue
        number = len(groups)
        group = []
        pending = [root]
        index[root] = number
        while pending:
            u = pending.pop()
            group.append(u)
            for v in back[u]:
                if index[v] == -1:
                    index[v] = number
                    pending.append(v)
        groups.append(group)
    return groups, index


def tight_cycle(adj):
    """DFS back-edge plus the current tree path, preserving parallel edge IDs."""
    done = set()
    for root in range(len(adj)):
        if root in done:
            continue
        stack = [(root, iter(adj[root]))]
        active = {root: 0}
        path = []
        while stack:
            u, children = stack[-1]
            edge = next(children, None)
            if edge is None:
                stack.pop()
                done.add(u)
                del active[u]
                if path:
                    path.pop()
            elif edge.v in active:
                return path[active[edge.v]:] + [edge.id]
            elif edge.v not in done:
                active[edge.v] = len(stack)
                path.append(edge.id)
                stack.append((edge.v, iter(adj[edge.v])))
    raise RuntimeError("未在紧边子图找到环")


def relax_sweeps(weighted, h, limit, stats):
    for _ in range(limit):
        updates = 0
        for edge, cost in weighted:
            candidate = h[edge.u] + cost
            if candidate < h[edge.v]:
                h[edge.v] = candidate
                updates += 1
        stats["bf_scans"] += len(weighted)
        stats["bf_updates"] += updates
        if updates == 0:
            break


def dual_and_cycle(graph, mean, stats, method, groups, index):
    a, b = mean.as_integer_ratio()
    weighted = [(edge, b * edge.w - a) for edge in graph.edges]
    # Initial labels represent the zero-weight arcs out of a universal source.
    h = [0] * graph.n
    if method == "global" or len(groups) == 1:
        relax_sweeps(weighted, h, graph.n - 1, stats)
    else:
        internal = [[] for _ in groups]
        outgoing = [[] for _ in groups]
        for entry in weighted:
            edge, _ = entry
            component = index[edge.u]
            buckets = internal if component == index[edge.v] else outgoing
            buckets[component].append(entry)
        for component, nodes in enumerate(groups):
            # Incoming labels are final. Shortest internal paths can be simple.
            relax_sweeps(internal[component], h, len(nodes) - 1, stats)
            relax_sweeps(outgoing[component], h, 1, stats)
            stats["scc_cross_scans"] += len(outgoing[component])
    tight = [[] for _ in h]
    reduced = {}
    for edge, cost in weighted:
        slack = cost + h[edge.u] - h[edge.v]
        if slack < 0:
            raise RuntimeError(f"负约化成本 {edge.id}")
        reduced[edge.id] = slack
        if slack == 0:
            tight[edge.u].append(edge)
    return dict(status="optimal", mean=[a, b], cycle=tight_cycle(tight),
                potential=h, slack=reduced, min_slack=min(reduced.values()))


def solve(graph, potential_method="scc"):
    if potential_method not in ("scc", "global"):
        raise ValueError("未知势算法")
    start = perf_counter_ns()
    groups, index = components(graph)
    internal = [[] for _ in groups]
    for e in graph.edges:
        if index[e.u] == index[e.v]:
            internal[index[e.u]].append(e)
    stats = dict(scc_count=len(groups), cyclic_scc_count=0, dp_scans=0, dp_updates=0,
                 bf_scans=0, bf_updates=0, scc_cross_scans=0, potential_method=potential_method)
    best = None
    for nodes, edges in zip(groups, internal):
        if not edges:
            continue
        stats["cyclic_scc_count"] += 1
        local = {u: i for i, u in enumerate(nodes)}
        arcs = [(local[e.u], local[e.v], e.w) for e in edges]
        q = component_mean(len(nodes), arcs, stats)
        if best is None or q < best:
            best = q
    value_end = perf_counter_ns()
    if best is None:
        cert = dict(status="acyclic", order=[nodes[0] for nodes in groups])
    else:
        cert = dual_and_cycle(graph, best, stats, potential_method, groups, index)
    stats.update(value_ns=value_end - start, certificate_ns=perf_counter_ns() - value_end)
    return cert, stats


def main():
    parser = argparse.ArgumentParser(description="生成有向多重图的精确最小平均权环证书")
    parser.add_argument("graph", help="图 JSON 文件")
    parser.add_argument("--stats", action="store_true", help="将各阶段工作量和计时写到 stderr")
    parser.add_argument("--potential-method", choices=("scc", "global"), default="scc",
                        help="势重标号使用分量拓扑次序（默认）或全图扫描（基线）")
    args = parser.parse_args()
    configure_cli_integers()
    try:
        cert, stats = solve(graph_from_json(read_json(args.graph)), args.potential_method)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"输入错误：{exc}\n")
    print(json.dumps(cert, ensure_ascii=False, indent=2))
    if args.stats:
        print(json.dumps(stats), file=sys.stderr)


if __name__ == "__main__":
    main()
