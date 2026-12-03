"""Enumerate every 4- or 5-edge subset on the canonical six-vertex graph."""
from itertools import combinations
import json


def probe():
    terminals = set("ABCDE")
    edges = [(a, b, 7) for a, b in combinations(sorted(terminals), 2)]
    edges += [(t, "H", 4) for t in sorted(terminals)]
    best = {}
    for count in (4, 5):
        for chosen in combinations(edges, count):
            vertices = {v for a, b, _ in chosen for v in (a, b)}
            if not terminals <= vertices or len(vertices) != count + 1:
                continue
            reached = {"A"}
            for _ in range(count):
                for a, b, _ in chosen:
                    if a in reached or b in reached:
                        reached.update((a, b))
            if reached != vertices:
                continue
            cost = sum(w for a, b, w in chosen)
            tag = "with_hub" if "H" in vertices else "terminals_only"
            if tag not in best or cost < best[tag]["cost"]:
                best[tag] = {"cost": cost, "edges": chosen}
    assert best["with_hub"]["cost"] == 20 and best["terminals_only"]["cost"] == 28
    return best


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
