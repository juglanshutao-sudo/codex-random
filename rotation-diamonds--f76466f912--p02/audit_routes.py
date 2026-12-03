"""Exhaust all paths in the two registered six-person controls; compare certificate lengths to BFS."""
from collections import Counter, deque
from itertools import permutations
import json
from pathlib import Path

from lab import checked
from routes import connect, verify_route

EXAMPLES = Path(__file__).parent / "examples"


def audit(graph):
    transitions = {(e["source"], e["rotation"]): e["target"] for e in graph["edges"]}
    routes = set()
    for seq in permutations(graph["rotations"]):
        state = graph["start"]
        for move in seq:
            state = transitions.get((state, move))
            if state is None:
                break
        if state == graph["end"]:
            routes.add(seq)
    if len(routes) != graph["paths"]:
        raise RuntimeError("enumerated paths differ from count")
    neighbors = {}
    for seq in routes:
        neighbors[seq] = {seq[:i] + (seq[i+1], seq[i]) + seq[i+2:] for i in range(len(seq)-1)} & routes
    histogram = Counter()
    for source in sorted(routes):
        distance = {source: 0}
        queue = deque([source])
        while queue:
            current = queue.popleft()
            for nxt in neighbors[current] - distance.keys():
                distance[nxt] = 1 + distance[current]
                queue.append(nxt)
        if set(distance) != routes:
            raise RuntimeError("commutation graph is disconnected")
        for target, d in distance.items():
            steps = connect(graph, source, target)
            check = verify_route(graph, steps)
            if not check["shortest"] or check["swaps"] != d:
                raise RuntimeError("witness and independently computed shortest distance disagree")
            histogram[d] += 1
    return dict(oracle=graph["oracle"], rotations=len(graph["rotations"]), stable_matchings=len(graph["states"]),
                local_squares=len(graph["diamonds"]), full_paths=len(routes),
                adjacent_route_pairs=sum(map(len,neighbors.values()))//2,
                paths_by_word=sorted("".join(str(graph["rotations"].index(x)) for x in r) for r in routes),
                ordered_pair_distances=dict(sorted(histogram.items())), certified_pairs=sum(histogram.values()))


if __name__ == "__main__":
    result = {}
    for name in ("cube", "chain-product"):
        case = json.loads((EXAMPLES / (name + ".json")).read_text())
        result[name] = audit(checked(case))
    print(json.dumps(result, indent=2))
