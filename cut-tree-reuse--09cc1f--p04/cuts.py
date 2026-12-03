"""Single-update all-pairs minimum-cut queries on simple undirected graphs."""
from dataclasses import dataclass
from random import Random
from time import perf_counter_ns

import networkx as nx


def integers(row, length):
    return (isinstance(row, (tuple, list)) and len(row) == length
            and all(type(i) is int for i in row))


def parse_case(case):
    if not isinstance(case, dict) or type(case.get("n")) is not int or case["n"] < 2:
        raise ValueError("n must be an integer >= 2")
    n = case["n"]
    graph = nx.Graph()
    graph.add_nodes_from(range(n))

    def endpoints(row, length):
        if (not integers(row, length) or not 0 <= row[0] < n
                or not 0 <= row[1] < n or row[0] == row[1]):
            raise ValueError(f"expected {length} integers with distinct in-range endpoints: {row}")

    if not isinstance(case.get("edges"), list) or not isinstance(case.get("queries"), list):
        raise ValueError("edges and queries must be arrays")
    for edge in case["edges"]:
        endpoints(edge, 3)
        a, b, cap = edge
        if cap < 0 or graph.has_edge(a, b):
            raise ValueError(f"negative capacity or repeated edge: {edge}")
        graph.add_edge(a, b, capacity=cap)
    update = case.get("update")
    endpoints(update, 3)
    if not graph.has_edge(*update[:2]) or update[2] < 0:
        raise ValueError("update must set an existing edge to a nonnegative capacity")
    for pair in case["queries"]:
        endpoints(pair, 2)
    return graph, tuple(update), [tuple(pair) for pair in case["queries"]]


def change(graph, update):
    a, b, new = update
    updated = graph.copy()
    updated[a][b]["capacity"] = new
    return updated, new - graph[a][b]["capacity"]


def mask(nodes):
    return sum(1 << i for i in nodes)


def separates(side, a, b):
    return bool(((side >> a) ^ (side >> b)) & 1)


def capacity(graph, side):
    return sum(d["capacity"] for u, v, d in graph.edges(data=True) if separates(side, u, v))


@dataclass
class Snapshot:
    tree: nx.Graph
    sides: dict
    flows: int
    elapsed_ns: int


def snapshot(graph):
    start = perf_counter_ns()
    flows = 0

    def count_flow(*args, **kwargs):
        nonlocal flows
        flows += 1
        return nx.algorithms.flow.edmonds_karp(*args, **kwargs)

    tree = nx.gomory_hu_tree(graph, capacity="capacity", flow_func=count_flow)
    # Postorder subtree masks represent the component below each removed edge.
    order = list(nx.bfs_edges(tree, 0))
    branches = {u: 1 << u for u in tree}
    sides = {}
    for parent, child in reversed(order):
        sides[parent, child] = sides[child, parent] = branches[child]
        branches[parent] |= branches[child]
    return Snapshot(tree, sides, flows, perf_counter_ns() - start)


def bottlenecks(snap, s, t, first_only=False):
    path = nx.shortest_path(snap.tree, s, t)
    edges = list(zip(path, path[1:]))
    if first_only:
        edge = min(edges, key=lambda e: snap.tree.edges[e]["weight"])
        return snap.tree.edges[edge]["weight"], [edge]
    value = min(snap.tree[u][v]["weight"] for u, v in edges)
    return value, [e for e in edges if snap.tree.edges[e]["weight"] == value]


def independent_cut(graph, s, t):
    value, (one, _) = nx.minimum_cut(graph, s, t, flow_func=nx.algorithms.flow.preflow_push)
    return value, mask(one)


@dataclass(frozen=True)
class Answer:
    value: int
    side: int
    source: str
    edge: tuple | None = None
    old: int | None = None


METHODS = ("direct", "rebuild", "single", "uniform", "all", "memo", "adaptive")


def tree_answer(snap, s, t):
    value, (edge,) = bottlenecks(snap, s, t, first_only=True)
    return Answer(value, snap.sides[edge], "new-tree", edge)


def old_answer(snap, update, delta, s, t, selection, seed):
    if selection == "uniform":
        s, t = sorted((s, t))
    value, candidates = bottlenecks(snap, s, t, first_only=(selection == "single"))
    if selection == "uniform":
        # Canonical path order and a seed per unordered pair. The draw does not
        # observe the update and stays fixed across repeated queries.
        rng = Random(f"{seed}/{s}/{t}")
        candidates = [rng.choice(candidates)]
    if selection == "adaptive" and delta > 0 and len(candidates) > 2:
        # Intersection with the update path is contiguous in this tree path.
        candidates = [candidates[0], candidates[-1]]
    for edge in candidates:
        side = snap.sides[edge]
        if delta == 0 or (delta < 0) == separates(side, *update[:2]):
            return Answer(value + min(delta, 0), side, "old-witness", edge, value)
    return None


def flow_answer(graph, s, t):
    value, side = independent_cut(graph, s, t)
    return Answer(value, side, "flow")


def batch_cached(old, updated, update, delta, queries, method, seed):
    """Certify unordered pairs once; resolve all remaining pairs together."""
    keys = [tuple(sorted(pair)) for pair in queries]
    resolved = {}
    pending = []
    for pair in dict.fromkeys(keys):
        witness = old_answer(old, update, delta, *pair, method, seed)
        if witness is None:
            pending.append(pair)
        else:
            resolved[pair] = witness
    use_tree = method == "adaptive" and len(pending) >= len(updated) - 1
    if use_tree:
        fresh = snapshot(updated)
        for pair in pending:
            resolved[pair] = tree_answer(fresh, *pair)
        flows = fresh.flows
    else:
        for pair in pending:
            resolved[pair] = flow_answer(updated, *pair)
        flows = len(pending)
    answers = [resolved[pair] for pair in keys]
    route = "none" if not pending else ("tree" if use_tree else "flow")
    return answers, flows, {"distinct_misses": len(pending), "fallback_mode": route}


def run(graph, update, queries, method, old=None, seed=20261202):
    """Time graph copy, update, and answers; expose the separate snapshot charge."""
    if method not in METHODS:
        raise ValueError(f"unknown method {method}")
    needs_old = method not in ("direct", "rebuild")
    if needs_old and old is None:
        old = snapshot(graph)
    start = perf_counter_ns()
    updated, delta = change(graph, update)
    extra = {}
    if method in ("memo", "adaptive"):
        answers, flows, extra = batch_cached(old, updated, update, delta, queries, method, seed)
    elif method == "rebuild":
        fresh = snapshot(updated)
        answers = [tree_answer(fresh, s, t) for s, t in queries]
        flows = fresh.flows
    else:
        answers = []
        flows = 0
        for s, t in queries:
            witness = old_answer(old, update, delta, s, t, method, seed) if needs_old else None
            if witness is None:
                witness = flow_answer(updated, s, t)
                flows += 1
            answers.append(witness)
    hits = sum(answer.source == "old-witness" for answer in answers)
    elapsed = perf_counter_ns() - start
    build_ns = old.elapsed_ns if needs_old else 0
    build_flows = old.flows if needs_old else 0
    return answers, {
        "queries": len(queries), "hits": hits, "warm_flows": flows,
        "initial_flows": build_flows, "cold_flows": build_flows + flows,
        "warm_ns": elapsed, "initial_ns": build_ns, "cold_ns": elapsed + build_ns,
        **extra,
    }


def exhaustive(graph):
    """Enumerate the 2^(n-1)-1 unoriented nontrivial partitions exactly once."""
    if len(graph) > 9:
        raise ValueError("exhaustive verification supports up to 9 nodes")
    return [(side, capacity(graph, side)) for side in range(1, (1 << len(graph)) - 1, 2)]


def audit(graph, update, queries, answers):
    updated, delta = change(graph, update)
    partitions = exhaustive(updated) if len(graph) <= 9 else None
    old_partitions = exhaustive(graph) if partitions is not None else None
    for (s, t), answer in zip(queries, answers, strict=True):
        expected = (min(cap for side, cap in partitions if separates(side, s, t))
                    if partitions is not None else independent_cut(updated, s, t)[0])
        if (answer.value != expected or not separates(answer.side, s, t)
                or capacity(updated, answer.side) != expected):
            raise AssertionError(f"incorrect cut for {(s, t)}: {answer}")
        if answer.source == "old-witness":
            old_value = (min(cap for side, cap in old_partitions if separates(side, s, t))
                         if old_partitions is not None else independent_cut(graph, s, t)[0])
            if (answer.old != old_value or capacity(graph, answer.side) != answer.old
                    or (delta and separates(answer.side, *update[:2]) != (delta < 0))):
                raise AssertionError(f"incorrect old witness for {(s, t)}: {answer}")
    return "exhaustive" if partitions is not None else "preflow-push"
