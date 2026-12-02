"""Adjust a small connected leveling network with one fixed datum (standard library)."""
import argparse
from collections import deque
from dataclasses import dataclass
import json
import math
from pathlib import Path


def dot(a, b):
    return math.fsum(x * y for x, y in zip(a, b, strict=True))


def cholesky(a):
    n = len(a)
    lower = [[0.] * n for _ in a]
    for i in range(n):
        for j in range(i + 1):
            v = a[i][j] - dot(lower[i][:j], lower[j][:j])
            if i == j:
                if v <= 0:
                    raise ValueError("Numerically singular network. Check the sigma range.")
                lower[i][j] = math.sqrt(v)
            else:
                lower[i][j] = v / lower[j][j]
    return lower


def forward_solve(lower, rhs):
    n = len(rhs)
    y = [0.] * n
    for i in range(n):
        y[i] = (rhs[i] - dot(lower[i][:i], y[:i])) / lower[i][i]
    return y


def solve(lower, rhs):
    n = len(rhs)
    y = forward_solve(lower, rhs)
    x = [0.] * n
    for i in reversed(range(n)):
        v = math.fsum(lower[j][i] * x[j] for j in range(i + 1, n))
        x[i] = (y[i] - v) / lower[i][i]
    return x


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be finite and numeric")
    return value


@dataclass(frozen=True)
class Edge:
    id: str
    src: str
    dst: str
    dh_m: float
    sigma_mm: float


class Network:
    def __init__(self, data):
        self.nodes = data["nodes"]
        self.datum = data["datum"]
        self.height_m = number(data["height_m"], "height_m")
        if not isinstance(self.nodes, list) or len(self.nodes) < 2 or not all(
                isinstance(n, str) and n for n in self.nodes):
            raise ValueError("nodes must list two or more named points")
        if len(set(self.nodes)) != len(self.nodes) or self.datum not in self.nodes:
            raise ValueError("nodes must be unique and include the datum")
        self.free = [n for n in self.nodes if n != self.datum]
        self.edges = []
        ids = set()
        for e in data["edges"]:
            edge = Edge(e["id"], e["from"], e["to"], number(e["dh_m"], "dh_m"),
                        number(e["sigma_mm"], "sigma_mm"))
            if not isinstance(edge.id, str) or not edge.id or edge.id in ids:
                raise ValueError("edge IDs must be unique nonempty names")
            if edge.src not in self.nodes or edge.dst not in self.nodes or edge.src == edge.dst:
                raise ValueError(f"Unknown or repeated endpoints for {edge.id}")
            if edge.sigma_mm <= 0:
                raise ValueError(f"Non-positive sigma for {edge.id}")
            self.edges.append(edge)
            ids.add(edge.id)
        self.rows = [[int(n == e.dst) - int(n == e.src) for n in self.free]
                     for e in self.edges]
        self.tree = self.tree_operator()
        self.cycle_columns = self.whitened_cycle_columns()

    def tree_operator(self):
        # Breadth-first, with input order breaking ties. Each row is a signed path.
        neighbors = {n: [] for n in self.nodes}
        for i, e in enumerate(self.edges):
            neighbors[e.src].append((e.dst, i, 1))
            neighbors[e.dst].append((e.src, i, -1))
        queue = deque([self.datum])
        paths = {self.datum: [0.] * len(self.edges)}
        while queue:
            n = queue.popleft()
            for v, i, sign in neighbors[n]:
                if v in paths:
                    continue
                paths[v] = paths[n].copy()
                paths[v][i] = sign
                queue.append(v)
        if len(paths) != len(self.nodes):
            raise ValueError("Disconnected points: " + ", ".join(n for n in self.nodes if n not in paths))
        return [paths[n] for n in self.free]

    def fit_operator(self, weighted):
        weights = [1 / e.sigma_mm ** 2 if weighted else 1. for e in self.edges]
        atw = [[row[k] * w for row, w in zip(self.rows, weights)] for k in range(len(self.free))]
        normal = [[dot(row, col) for col in zip(*self.rows)] for row in atw]
        lower = cholesky(normal)
        return list(zip(*(solve(lower, col) for col in zip(*atw))))

    def whitened_cycle_columns(self):
        # C consists of each chord minus its signed tree path. Bridge columns are
        # identically zero. Whitening independent closures avoids subtracting a
        # near-unit leverage from 1 on highly precise observations.
        cycles = []
        paths = list(zip(*self.tree))
        for i, row in enumerate(self.rows):
            cycle = [int(i == j) - dot(row, path) for j, path in enumerate(paths)]
            if any(cycle):
                cycles.append(cycle)
        if not cycles:
            return [[] for _ in self.edges]
        scaled = [[c * e.sigma_mm for c, e in zip(row, self.edges)] for row in cycles]
        lower = cholesky([[dot(a, b) for b in scaled] for a in scaled])
        return [forward_solve(lower, column) for column in zip(*cycles)]

    def diagnostics(self, gain, observations_mm):
        x = [dot(row, observations_mm) for row in gain]
        closures = [dot(row, observations_mm) for row in zip(*self.cycle_columns)]
        out = []
        for column, edge in zip(self.cycle_columns, self.edges):
            norm = math.hypot(*column)
            redundancy = (edge.sigma_mm * norm) ** 2
            projection = dot(column, closures)
            residual = edge.sigma_mm ** 2 * projection
            z = projection / norm if norm else None
            out.append(dict(edge=edge.id, residual_mm=residual, redundancy=redundancy, z=z))
        return x, out


def adjust(net):
    observations = [e.dh_m * 1000 for e in net.edges]
    gain = net.fit_operator(True)
    estimates, edges = net.diagnostics(gain, observations)
    heights = {net.datum: net.height_m}
    heights.update({n: net.height_m + x / 1000 for n, x in zip(net.free, estimates)})
    return dict(heights_m=heights, diagnostics=edges, degrees_of_freedom=len(net.edges) - len(net.free))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network", type=Path, help="JSON survey, e.g. examples/triangle.json")
    args = parser.parse_args()
    try:
        data = json.loads(args.network.read_text())
        result = adjust(Network(data))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
        parser.exit(2, f"Invalid survey: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
