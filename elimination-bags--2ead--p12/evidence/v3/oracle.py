"""Independent prefix oracle using all 8! orders, explicit sets and physical fill."""
from collections import Counter
from itertools import combinations, permutations
from pathlib import Path
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from decisions import explain
from formats import parse_graph

root = Path(__file__).resolve().parents[2]
graph = parse_graph((root / "examples/min-fill-gap.gr").read_text())
adjacency = graph.neighbors()


def width(order):
    work = {v: nodes.copy() for v, nodes in adjacency.items()}
    peak = -1
    for v in order:
        nodes = work.pop(v)
        peak = max(peak, len(nodes))
        for x, y in combinations(nodes, 2):
            work[x].add(y)
            work[y].add(x)
        for x in nodes:
            work[x].remove(v)
    return peak


counts = Counter()
prefix_min = {}
for order in permutations(adjacency):
    value = width(order)
    counts[value] += 1
    for length in range(len(order) + 1):
        prefix = order[:length]
        prefix_min[prefix] = min(value, prefix_min.get(prefix, value))
report = explain(graph)
route = tuple(report["order"])
for step in report["steps"]:
    assert step["attainable_width"] == prefix_min[route[:step["step"]]]
for prefix in [(), (8,), (8, 1), (8, 3), (4, 5, 1), (1, 7, 2, 3), route]:
    report = explain(graph, list(prefix))
    assert report["attainable_width"] == prefix_min[prefix]
    for alt in report["next_choices"]:
        expected = prefix_min[prefix + (alt["vertex"],)]
        assert alt["attainable_width"] == expected
        assert width(prefix + tuple(alt["optimal_completion"])) == expected
print(json.dumps({"orders": sum(counts.values()), "width_histogram": dict(sorted(counts.items())),
                  "prefixes_indexed": len(prefix_min), "selected_prefixes_checked": 7,
                  "starting_choices": {v: prefix_min[(v,)] for v in adjacency},
                  "choices_after_8": {v: prefix_min[(8,v)] for v in adjacency if v!=8}}, indent=2))
