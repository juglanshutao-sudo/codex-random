"""Run the V2 certificate regression with actual multigraphs."""
from copy import deepcopy
import json
from pathlib import Path

from spool import Graph, load, replay, solve
from validate import make_graph, rejects


def result(raw, detour):
    graph = Graph(raw)
    plan = solve(graph)
    node = graph.start
    for edge_id in detour:
        target, weight = graph.advance(node, edge_id)
        plan["walk"].append({"from": node, "to": target, "edge": edge_id, "weight": weight, "repeat": True})
        node = target
    return graph, plan


def main():
    report = {"reviewer_loop": replay(Graph(load(Path("examples/free-ring.json"))),
                                      load(Path("examples/free-ring.plan.json")))}
    triangle = make_graph([("a","b",0), ("b","c",0), ("c","a",0)])
    graph, plan = result(triangle, ["e0","e1","e2"])
    report["triangle"] = replay(graph, plan)
    assert report["triangle"]["zero_cost_detour_steps"] == 3
    bridge = make_graph([("a","b",0), ("b","c",1)])
    graph, plan = result(bridge, ["e0","e0"])
    report["odd_and_free_out_back"] = replay(graph, plan)
    assert report["odd_and_free_out_back"]["zero_cost_detour_steps"] == 2
    positive = make_graph([("a","b",3)])
    graph, plan = result(positive, ["e0","e0"])
    report["positive_detour_rejected"] = rejects(lambda: replay(graph, plan))
    assert "positive cost" in report["positive_detour_rejected"]
    graph, plan = result(bridge, [])
    bad = deepcopy(plan)
    pair = bad["pairs"][0]
    pair["edges"] = ["e0", "e0"] + pair["edges"]
    report["phantom_zero_copies_rejected"] = rejects(lambda: replay(graph, bad))
    assert "lacks a claimed copy" in report["phantom_zero_copies_rejected"]
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
