"""Offline walk planning over unit-cost, four-neighbour warehouse grids."""
import argparse
from collections import deque
from dataclasses import dataclass
import json
from pathlib import Path
import sys

EXACT_LIMIT = 16
STEPS = ((1, 0), (0, 1), (-1, 0), (0, -1))


@dataclass
class Warehouse:
    grid: list
    points: list

    @classmethod
    def parse(cls, obj):
        if not isinstance(obj, dict):
            raise ValueError("input must be an object")
        grid = obj.get("grid")
        if not isinstance(grid, list) or not grid or not all(isinstance(s, str) and s for s in grid):
            raise ValueError("grid must contain nonempty strings")
        if any(len(s) != len(grid[0]) or set(s) - {".", "#"} for s in grid):
            raise ValueError("grid must be rectangular and contain only . and #")
        picks = obj.get("picks")
        if not isinstance(picks, list):
            raise ValueError("picks must be an array of [x,y] points")
        points = []
        for index, xy in enumerate([obj.get("depot"), *picks]):
            if not isinstance(xy, list) or len(xy) != 2 or any(type(v) is not int for v in xy):
                raise ValueError(f"point {index} must contain two integers")
            x, y = xy
            if not (0 <= y < len(grid) and 0 <= x < len(grid[0])) or grid[y][x] != ".":
                raise ValueError(f"point {index} is outside the grid or blocked")
            points.append((x, y))
        if len(set(points)) != len(points):
            raise ValueError("duplicate depot/pick coordinates")
        return cls(grid, points)


class Closure:
    """One BFS tree per service point for both matrix and walking instructions."""
    def __init__(self, warehouse):
        self.warehouse = warehouse
        self.dist = []
        self.trees = []
        for root in warehouse.points:
            distances = {root: 0}
            tree = {root: None}
            queue = deque([root])
            while queue:
                x, y = queue.popleft()
                for dx, dy in STEPS:
                    a, b = x + dx, y + dy
                    if not (0 <= b < len(warehouse.grid) and 0 <= a < len(warehouse.grid[0])):
                        continue
                    if warehouse.grid[b][a] != "." or (a, b) in tree:
                        continue
                    tree[a, b] = (x, y)
                    distances[a, b] = distances[x, y] + 1
                    queue.append((a, b))
            for i, point in enumerate(warehouse.points):
                if point not in tree:
                    raise ValueError(f"point {i} is unreachable from depot")
            self.dist.append([distances[p] for p in warehouse.points])
            self.trees.append(tree)

    def walk(self, order):
        points = self.warehouse.points
        walk = [points[0]]
        for first, second in zip(order, order[1:]):
            node = points[second]
            segment = []
            while node != points[first]:
                segment.append(node)
                node = self.trees[first][node]
            walk.extend(reversed(segment))
        return walk


def nearest(dist):
    remaining = set(range(1, len(dist)))
    order = [0]
    comparisons = 0
    while remaining:
        current = order[-1]
        choice = min(remaining, key=lambda p: (dist[current][p], p))
        comparisons += len(remaining)
        order.append(choice)
        remaining.remove(choice)
    return order + [0], {"nn_candidates": comparisons}


def two_opt(dist):
    order, stats = nearest(dist)
    n = len(order) - 2
    checks = moves = 0
    while True:
        best_gain, best_move = 0, None
        for i in range(1, n):
            a, b = order[i - 1], order[i]
            for j in range(i + 1, n + 1):
                c, d = order[j], order[j + 1]
                gain = dist[a][b] + dist[c][d] - dist[a][c] - dist[b][d]
                checks += 1
                if gain > best_gain:
                    best_gain, best_move = gain, (i, j)
        if best_move is None:
            break
        i, j = best_move
        order[i:j + 1] = reversed(order[i:j + 1])
        moves += 1
    return order, {**stats, "two_opt_checks": checks, "two_opt_moves": moves}


def exact(dist):
    n = len(dist) - 1
    if n > EXACT_LIMIT:
        raise ValueError(f"exact supports at most {EXACT_LIMIT} picks")
    if not n:
        return [0, 0], {"dp_states": 0}
    # Masks omit the depot. For (S,j), remove j and minimize over predecessor k.
    costs, parents = {}, {}
    for end in range(n):
        key = (1 << end, end)
        costs[key], parents[key] = dist[0][end + 1], -1
    for mask in range(1, 1 << n):
        subset = mask
        while subset:
            bit = subset & -subset
            subset ^= bit
            end = bit.bit_length() - 1
            previous = mask ^ bit
            if not previous:
                continue
            candidates = previous
            best = float("inf")
            while candidates:
                kbit = candidates & -candidates
                candidates ^= kbit
                k = kbit.bit_length() - 1
                cost = costs[previous, k] + dist[k + 1][end + 1]
                if cost < best:
                    best, parent = cost, k
            costs[mask, end], parents[mask, end] = best, parent
    mask = (1 << n) - 1
    end = min(range(n), key=lambda j: costs[mask, j] + dist[j + 1][0])
    reverse = []
    while mask:
        reverse.append(end + 1)
        old_end = end
        end = parents[mask, old_end]
        mask ^= 1 << old_end
    return [0, *reversed(reverse), 0], {"dp_states": len(costs)}


SOLVERS = {"nearest": nearest, "two-opt": two_opt, "exact": exact}


def route_record(closure, method, order, stats):
    walk = closure.walk(order)
    steps = sum(closure.dist[a][b] for a, b in zip(order, order[1:]))
    points, grid = closure.warehouse.points, closure.warehouse.grid
    if order[0] != 0 or order[-1] != 0 or sorted(order[1:-1]) != list(range(1, len(points))):
        raise AssertionError("invalid stop order")
    if len(walk) != steps + 1 or walk[0] != points[0] or walk[-1] != points[0]:
        raise AssertionError("distance/endpoint mismatch")
    if not set(points).issubset(walk) or any(grid[y][x] != "." for x, y in walk):
        raise AssertionError("walk misses picks or hits a wall")
    if any(abs(a - c) + abs(b - d) != 1 for (a, b), (c, d) in zip(walk, walk[1:])):
        raise AssertionError("nonadjacent steps")
    return dict(method=method, steps=steps, stop_order=order, walk=walk, counts=stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="warehouse JSON with grid, depot, picks")
    parser.add_argument("--method", choices=[*SOLVERS, "all"], default="all")
    parser.add_argument("--tie-order", choices=("input", "coordinate"), default="input",
                        help="point numbering for equal-cost choices, default: original input order")
    args = parser.parse_args()
    try:
        warehouse = Warehouse.parse(json.loads(args.input.read_text(encoding="utf-8")))
        methods = SOLVERS if args.method == "all" else [args.method]
        if "exact" in methods and len(warehouse.points) - 1 > EXACT_LIMIT:
            raise ValueError(f"exact supports at most {EXACT_LIMIT} picks; select a heuristic")
        input_indices = list(range(len(warehouse.points)))
        if args.tie_order == "coordinate":
            input_indices = [0, *sorted(input_indices[1:], key=warehouse.points.__getitem__)]
            warehouse = Warehouse(warehouse.grid, [warehouse.points[i] for i in input_indices])
        closure = Closure(warehouse)
        records = [route_record(closure, method, *SOLVERS[method](closure.dist)) for method in methods]
        result = {"points": warehouse.points, "routes": records}
        if args.tie_order == "coordinate":
            result.update(tie_order=args.tie_order, input_point_indices=input_indices)
        print(json.dumps(result, separators=(",", ":")))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"aisle: {exc}\n")


if __name__ == "__main__":
    main()
