"""Tiny-instance oracle. No imports from the postman implementation."""
import heapq
import json
import sys
from collections import defaultdict
from pathlib import Path


def search(graph):
    adjacency = defaultdict(list)
    for index, edge in enumerate(graph["edges"]):
        u, v = edge["u"], edge["v"]
        bit = 1 << index
        for source, target in ((u, v), (v, u)):
            adjacency[source].append((target, bit, edge["weight"]))
    start = graph["start"]
    target_mask = (1 << len(graph["edges"])) - 1
    origin = (start, 0)
    best = {origin: 0}
    queue = [(0, origin)]
    settled = 0
    while queue:
        cost, state = heapq.heappop(queue)
        if cost != best[state]:
            continue
        settled += 1
        node, covered = state
        if state == (start, target_mask):
            return {"optimal_cost": cost, "settled_states": settled}
        for other, bit, weight in adjacency[node]:
            successor = (other, covered | bit)
            new_cost = cost + weight
            if successor not in best or new_cost < best[successor]:
                best[successor] = new_cost
                heapq.heappush(queue, (new_cost, successor))
    raise ValueError("closed covering walk unreachable")


if __name__ == "__main__":
    graph = json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
    if len(graph["edges"]) > 12:
        sys.exit("oracle only supports up to 12 edges")
    print(json.dumps(search(graph), indent=2))
