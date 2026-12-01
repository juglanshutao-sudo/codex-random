"""Stabilize a finite undirected integer sandpile with an absorbing sink."""
import argparse
from collections import deque
from itertools import product
import json
from math import prod
from pathlib import Path
import sys


class Graph:
    def __init__(self, data):
        if not isinstance(data, dict) or set(data) != {"vertices", "edges", "sink", "chips"}:
            raise ValueError("expected exactly the fields vertices, sink, edges and chips")
        names = data["vertices"]
        if not isinstance(names, list) or not names or any(not isinstance(v, str) or not v.strip() for v in names):
            raise ValueError("vertices must be a nonempty list of nonblank string labels")
        if len(set(names)) != len(names):
            raise ValueError("vertex labels must be unique")
        self.sink = data["sink"]
        if self.sink not in names:
            raise ValueError("sink must be a declared vertex")
        self.sites = [v for v in names if v != self.sink]
        self.rank = {v: i for i, v in enumerate(names)}
        self.adj = {v: {} for v in names}
        self.degree = dict.fromkeys(names, 0)
        if not isinstance(data["edges"], list):
            raise ValueError("edges must be a list of [u, v, multiplicity]")
        for i, edge in enumerate(data["edges"]):
            if not isinstance(edge, list) or len(edge) != 3:
                raise ValueError(f"edge {i} must be [u, v, multiplicity]")
            u, v, n = edge
            if not isinstance(u, str) or not isinstance(v, str) or u not in self.adj or v not in self.adj:
                raise ValueError(f"edge {i} has an undeclared endpoint")
            if type(n) is not int or n <= 0:
                raise ValueError(f"edge {i} multiplicity must be a positive integer")
            for a, b in ((u, v), (v, u)):
                self.adj[a][b] = self.adj[a].get(b, 0) + n
                self.degree[a] += n
        seen = {self.sink}
        todo = [self.sink]
        while todo:
            for v in self.adj[todo.pop()]:
                if v not in seen:
                    seen.add(v)
                    todo.append(v)
        if len(seen) != len(names):
            missing = [v for v in names if v not in seen]
            raise ValueError(f"vertices without a path to sink: {missing}")
        self.chips = data["chips"]
        if not isinstance(self.chips, dict) or set(self.chips) != set(self.sites):
            raise ValueError("chips must give exactly one height for each nonsink vertex")
        if any(type(h) is not int or h < 0 for h in self.chips.values()):
            raise ValueError("all chip heights must be nonnegative integers")

    def _firing_batch(self, v, heights):
        degree = self.degree[v]
        loss = degree - self.adj[v].get(v, 0)
        # k repetitions of (v,w) are legal if v can fire at each pair's
        # start and w can fire after receiving the v--w bundle.
        best_pair = None
        best_repeats = 1
        for w, copies in self.adj[v].items():
            if w in (v, self.sink) or copies < 2:
                continue
            surplus_w = heights[w] + copies - self.degree[w]
            if surplus_w < 0:
                continue
            external_v = loss - copies
            external_w = self.degree[w] - self.adj[w].get(w, 0) - copies
            limits = []
            if external_v:
                limits.append((heights[v] - degree) // external_v)
            if external_w:
                limits.append(surplus_w // external_w)
            # Sink connectivity guarantees an external edge at one endpoint.
            repeats = 1 + min(limits)
            if repeats > best_repeats:
                best_pair, best_repeats = w, repeats
        if best_pair is not None:
            return (v, best_pair), best_repeats
        return (v,), 1 + (heights[v] - degree) // loss

    def stabilize(self):
        heights = dict(self.chips)
        fires = dict.fromkeys(self.sites, 0)
        queue = deque(v for v in self.sites if heights[v] >= self.degree[v])
        scheduled = set(queue)
        flux = 0

        def enqueue(v):
            if heights[v] >= self.degree[v] and v not in scheduled:
                scheduled.add(v)
                queue.append(v)

        while queue:
            v = queue.popleft()
            scheduled.remove(v)
            if heights[v] < self.degree[v]:
                continue  # Already stabilized as the second endpoint of a pair.
            group, count = self._firing_batch(v, heights)
            for site in group:
                fires[site] += count
                for w, copies in self.adj[site].items():
                    if w in group:
                        continue  # Internal transfers cancel after a complete batch.
                    moved = count * copies
                    heights[site] -= moved
                    if w == self.sink:
                        flux += moved
                    else:
                        heights[w] += moved
                        enqueue(w)
            for site in group:
                enqueue(site)
        return heights, fires, flux

    def burn(self, heights):
        # Each layer burns simultaneously. Track edges to the still unburnt set.
        left = self.degree.copy()
        layers = [[self.sink]]
        burnt = {self.sink}
        while True:
            next_layer = []
            for v in layers[-1]:
                for w, count in self.adj[v].items():
                    if w not in burnt:
                        left[w] -= count
                        if heights[w] >= left[w]:
                            burnt.add(w)
                            next_layer.append(w)
            if not next_layer:
                break
            layers.append(sorted(next_layer, key=self.rank.__getitem__))
        unburnt = [v for v in self.sites if v not in burnt]
        return {"recurrent": not unburnt, "layers": layers, "unburnt": unburnt}

    def count(self, limit):
        # The reduced Laplacian is positive definite, so all leading pivots
        # are nonzero. Bareiss elimination uses exact integer divisions.
        matrix = [[(self.degree[v] if v == w else 0) - self.adj[v].get(w, 0)
                   for w in self.sites] for v in self.sites]
        previous = 1
        for k in range(len(matrix) - 1):
            pivot = matrix[k][k]
            for i in range(k + 1, len(matrix)):
                for j in range(k + 1, len(matrix)):
                    matrix[i][j] = (pivot * matrix[i][j] - matrix[i][k] * matrix[k][j]) // previous
            previous = pivot
        determinant = matrix[-1][-1] if matrix else 1
        space = prod(self.degree[v] for v in self.sites)
        count = None
        if space <= limit:
            count = sum(self.burn(dict(zip(self.sites, h)))["recurrent"]
                        for h in product(*(range(self.degree[v]) for v in self.sites)))
            if count != determinant:
                raise ArithmeticError("burn enumeration disagrees with reduced Laplacian determinant")
        return {"determinant": determinant, "stable_space": space, "enumerated_recurrent": count}


def distinct_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON file, or - to read standard input")
    parser.add_argument("--count", action="store_true", help="compute determinant and cross-check small stable spaces")
    parser.add_argument("--limit", type=int, default=10_000, help="maximum number of stable states to enumerate (default 10000)")
    args = parser.parse_args()
    try:
        if args.limit < 0:
            raise ValueError("--limit must be nonnegative")
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        graph = Graph(json.loads(raw, object_pairs_hook=distinct_keys))
        stable, fires, flux = graph.stabilize()
        result = {"stable": stable, "odometer": fires, "sink_flux": flux, "burn": graph.burn(stable)}
        if args.count:
            result["count"] = graph.count(args.limit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"input error: {exc}\n")


if __name__ == "__main__":
    main()
