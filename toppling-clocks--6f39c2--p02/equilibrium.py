"""Independent recurrent configurations from uniform wired spanning trees."""
import argparse
from collections import Counter
import json
from random import Random

from sandpile import neighbors, classify, measure, recurrent


def wired_edges(n):
    graph = neighbors(n)
    sink = len(graph)
    return [adj + (sink,) * (4 - len(adj)) for adj in graph]


def wilson(edges, rng):
    """Last exits of each walk give the loop-erased route into the tree."""
    sink = len(edges)
    in_tree = {sink}
    parent = [None] * sink
    for start in range(sink):
        vertex = start
        while vertex not in in_tree:
            direction = rng.randrange(4)
            parent[vertex] = direction
            vertex = edges[vertex][direction]
        vertex = start
        while vertex not in in_tree:
            in_tree.add(vertex)
            vertex = edges[vertex][parent[vertex]]
    return parent


def recurrent_board(edges, parent):
    """Inverse parallel-burning bijection; retain parallel boundary sink edges."""
    depth = {len(edges): 0}
    for start in range(len(edges)):
        path = []
        vertex = start
        seen = set()
        while vertex not in depth:
            if vertex in seen:
                return None
            seen.add(vertex)
            path.append(vertex)
            vertex = edges[vertex][parent[vertex]]
        for ancestor in reversed(path):
            depth[ancestor] = depth[vertex] + 1
            vertex = ancestor
    heights = []
    for vertex, directions in enumerate(edges):
        d = depth[vertex]
        previous = [i for i, target in enumerate(directions) if depth[target] == d - 1]
        heights.append(sum(depth[target] >= d for target in directions)
                       + previous.index(parent[vertex]))
    return heights


def experiment(side, samples, seed):
    rng = Random(seed)
    edges = wired_edges(side)
    graph = neighbors(side)
    boundary = [i for i, adj in enumerate(graph) if len(adj) < 4]
    interior = [i for i, adj in enumerate(graph) if len(adj) == 4]
    outcomes = Counter()
    edge_longer = 0
    for _ in range(samples):
        board = recurrent_board(edges, wilson(edges, rng))
        if not recurrent(board, graph):
            raise ArithmeticError("generated transient state")
        pair = [measure(board, rng.choice(sites), graph) for sites in (boundary, interior)]
        order = classify(*pair)
        outcomes[order] += 1
        if order == "discordant" and pair[0]["duration"] > pair[1]["duration"]:
            edge_longer += 1
    return dict(side=side, seed=seed, samples=samples, edge_longer_discordances=edge_longer, outcomes=dict(sorted(outcomes.items())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--samples', type=int, default=512)
    args = parser.parse_args()
    if not 1 <= args.samples <= 10000:
        parser.error('samples must be in 1..10000')
    print(json.dumps([experiment(n, args.samples, 23001+n) for n in (7,11,15)], indent=2))
