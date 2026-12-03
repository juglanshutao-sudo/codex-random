"""Replay false certificates and test two tempting shortcuts against explicit graphs."""
import json
import sys
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from graph_io import graph_from_json, read_json
from solve import solve
from verify import check


def cases():
    graph = graph_from_json(read_json(ROOT / "examples/multigraph.json"))
    good, _ = solve(graph)
    for field, value, label in [
            ("cycle", ["out-costly", "return"], "parallel-wrong-id"),
            ("cycle", ["out-cheap"], "open-walk"),
            ("cycle", ["missing"], "unknown-id"),
            ("cycle", [], "empty-walk"),
            ("cycle", ["out-cheap", "return"] * 2, "repeated-cycle"),
            ("potential", good["potential"][:-1], "missing-isolated-potential"),
            ("mean", [-6, 4], "unreduced"),
            ("mean", [-3, 0], "zero-denominator"),
            ("slack", {k: v for k, v in good["slack"].items() if k != "sink"}, "omit-sink-edge"),
            ("min_slack", False, "boolean-minimum")]:
        yield label, graph, {**good, field: value}
    bad = deepcopy(good)
    bad["slack"]["sink"] += 1
    yield "edit-slack", graph, bad
    bad = deepcopy(good)
    bad["potential"][1] += 1
    yield "negative-reduced-cost", graph, bad
    bad = deepcopy(good)
    bad.update(mean=[-100, 1], potential=[0]*graph.n,
               slack={e.id: e.w+100 for e in graph.edges})
    bad["min_slack"] = min(bad["slack"].values())
    yield "valid-lower-bound-wrong-upper", graph, bad
    yield "false-dag", graph, {"status": "acyclic", "order": list(range(graph.n))}
    dag = graph_from_json(read_json(ROOT / "examples/dag.json"))
    yield "reversed-dag", dag, {"status": "acyclic", "order": list(range(dag.n))}
    yield "duplicate-vertex", dag, {"status": "acyclic", "order": [3, 2, 1, 0, 0]}


def counterexamples():
    # This adaptation of the paper's graph has no pair of opposite arcs.
    graph = graph_from_json(read_json(ROOT / "examples/backpointer.json"))
    layers = [{0: 0}]
    for _ in range(graph.n):
        nxt = {}
        for e in graph.edges:
            if e.u in layers[-1]:
                cost = layers[-1][e.u] + e.w
                if e.v not in nxt or cost < nxt[e.v]:
                    nxt[e.v] = cost
        layers.append(nxt)
    reachable = {k: row[7] for k, row in enumerate(layers) if 7 in row}
    ratios = {k: Fraction(reachable[8]-cost, 8-k) for k, cost in reachable.items() if k < 8}
    arcs = {(e.u, e.v) for e in graph.edges}
    cert, _ = solve(graph)
    assert check(graph, cert)["mean"] == [1, 1]
    maximum = max(ratios.values())
    maximizing_k = [k for k, value in ratios.items() if value == maximum]
    assert maximum == Fraction(*cert["mean"]) and maximizing_k == [3, 6]
    assert all((v, u) not in arcs for u, v in arcs)
    big = graph_from_json(read_json(ROOT / "examples/near-tie.json"))
    q, _ = solve(big)
    known = Fraction(36028797018963969, 2)
    worse = Fraction(big.edges[0].w)
    assert Fraction(*q["mean"]) == known < worse and float(known) == float(worse)
    rejects = []
    for label, g, example in cases():
        try:
            check(g, example)
        except ValueError as exc:
            rejects.append(dict(case=label, reason=str(exc), certificate=example))
        else:
            raise AssertionError(f"accepted forged certificate {label}")
    return dict(
        wrong_length=dict(graph="examples/backpointer.json", target=7, exact_k_costs=reachable,
                          ratios={k: str(v) for k, v in ratios.items()}, maximizing_k=maximizing_k,
                          selected_maximizing_k=6, suggested_length=2, has_length_two_cycle=False,
                          certified_cycle=cert["cycle"], certificate_mean=cert["mean"]),
        float_tie=dict(graph="examples/near-tie.json", better=str(known), worse=str(worse),
                       binary64_hex=[float(known).hex(), float(worse).hex()], certificate=q),
        rejected=rejects)


if __name__ == "__main__":
    print(json.dumps(counterexamples(), indent=2, ensure_ascii=False))
