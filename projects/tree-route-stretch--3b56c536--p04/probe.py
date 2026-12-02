"""V0: enumerate the four-cycle support and exercise loop erasure independently."""
import json
import random
from collections import Counter
from itertools import combinations


def trial(seed, graph):
    rng = random.Random(seed)
    attached = {0}
    edges = set()
    erased = 0
    for start in graph:
        if start in attached:
            continue
        walk = [start]
        while walk[-1] not in attached:
            neighbor = rng.choice(graph[walk[-1]])
            if neighbor in walk:
                stop = walk.index(neighbor) + 1
                erased += len(walk) - stop
                del walk[stop:]
            else:
                walk.append(neighbor)
        for u, v in zip(walk, walk[1:]):
            edges.add(tuple(sorted((u, v))))
        attached.update(walk)
    return frozenset(edges), erased


def run():
    graph = {0: (1, 2), 1: (0, 3), 2: (0, 3), 3: (1, 2)}
    square = frozenset((u, v) for u in graph for v in graph[u] if u < v)
    # Deleting any single edge of a simple cycle produces a spanning path.
    support = {frozenset(tree) for tree in combinations(sorted(square), 3)}
    counts = Counter()
    erased = 0
    draws = 4096
    for seed in range(draws):
        tree, n = trial(seed, graph)
        assert tree in support
        missing, = square - tree
        counts[missing] += 1
        erased += n
    assert len(counts) == 4 and erased > 0
    return {
        'seeds': [0, draws - 1], 'draws': draws, 'uniform_expected_per_tree': draws // 4,
        'counts_by_omitted_edge': {f'{u}-{v}': counts[u, v] for u, v in sorted(square)},
        'erased_walk_vertices': erased,
        'max_probability_error': max(abs(n / draws - 0.25) for n in counts.values()),
    }


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
