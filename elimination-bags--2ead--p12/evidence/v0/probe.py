"""Check subset closure against physical elimination over all prefix orders."""
from itertools import combinations, permutations
from pathlib import Path
import json
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from exact import optimal_order, residual_neighbors


def eliminate(graph, vertex):
    neighbors = graph.pop(vertex)
    for u in neighbors:
        graph[u].discard(vertex)
        graph[u].update(neighbors - {u})
    return len(neighbors)


def run():
    rng = random.Random(1201)
    comparisons = 0
    permutations_checked = 0
    for n in range(1, 7):
        for density in [0, .25, .55, .8, 1]:
            graph = {i: set() for i in range(n)}
            for x, y in combinations(graph, 2):
                if rng.random() < density:
                    graph[x].add(y)
                    graph[y].add(x)
            masks = [sum(1 << i for i in neighbors) for neighbors in graph.values()]
            best = n
            for order in permutations(graph):
                work = {v: set(values) for v, values in graph.items()}
                removed = 0
                width = 0
                for v in order:
                    expected = sum(1 << j for j in work[v])
                    assert residual_neighbors(masks, removed, v) == expected
                    comparisons += 1
                    width = max(width, eliminate(work, v))
                    removed |= 1 << v
                best = min(best, width)
                permutations_checked += 1
            exact, witness = optimal_order(masks)
            assert exact == best
            work = {v: set(values) for v, values in graph.items()}
            assert max(eliminate(work, v) for v in witness) == best
    return dict(graphs=30, orders=permutations_checked,
                residual_comparisons=comparisons, status="pass", seed=1201)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
