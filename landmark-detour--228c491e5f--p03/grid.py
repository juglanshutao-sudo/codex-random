"""A four-neighbour, unit-cost graph. Coordinates increase east and south."""
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush

DIRECTIONS = {">": (1, 0), "v": (0, 1), "<": (-1, 0), "^": (0, -1)}


class Grid:
    def __init__(self, rows):
        self.rows = tuple(rows)
        self.height = len(self.rows)
        if not self.height or not self.rows[0]:
            raise ValueError("map must have at least one cell")
        self.width = len(self.rows[0])
        self.out = {}
        self.directed = False
        if any(len(row) != self.width or set(row) - set(".#<>^v") for row in self.rows):
            raise ValueError("use a rectangular map of . # > < ^ v")
        for y, row in enumerate(self.rows):
            for x, cell in enumerate(row):
                if cell == "#":
                    continue
                self.directed |= cell in DIRECTIONS
                moves = [DIRECTIONS[cell]] if cell in DIRECTIONS else DIRECTIONS.values()
                neighbours = []
                for dx, dy in moves:
                    nx, ny = x + dx, y + dy
                    if (0 <= nx < self.width and 0 <= ny < self.height
                            and self.rows[ny][nx] != "#"):
                        neighbours.append(ny * self.width + nx)
                self.out[y*self.width+x] = neighbours
        if not self.out:
            raise ValueError("map must contain a passable cell")
        self.back = self.out
        if self.directed:
            self.back = {u: [] for u in self.out}
            for u, neighbours in self.out.items():
                for v in neighbours:
                    self.back[v].append(u)

    def xy(self, vertex):
        return vertex % self.width, vertex // self.width

    def vertex(self, x, y):
        v = y * self.width + x
        if not (0 <= x < self.width and 0 <= y < self.height and v in self.out):
            raise ValueError(f"coordinate ({x},{y}) is blocked or outside map")
        return v

    def manhattan(self, u, v):
        x, y = self.xy(u)
        tx, ty = self.xy(v)
        return abs(x-tx) + abs(y-ty)

    def corners(self, budget):
        if not 0 <= budget <= min(4, len(self.out)):
            raise ValueError("landmark budget must be 0..4 and fit passable cells")
        w, h = self.width, self.height
        selected = []
        for corner in [0, w-1, w*h-1, w*(h-1)][:budget]:
            selected.append(min((v for v in self.out if v not in selected),
                                key=lambda v: (self.manhattan(v, corner), v)))
        return selected


def bfs(edges, start):
    distance = {start: 0}
    queue = deque([start])
    scans = 0
    while queue:
        u = queue.popleft()
        for v in edges[u]:
            scans += 1
            if v not in distance:
                distance[v] = distance[u]+1
                queue.append(v)
    return distance, scans


class Landmarks:
    def __init__(self, grid, budget):
        self.vertices = grid.corners(budget)
        self.tables = []
        self.scans = self.entries = 0
        for vertex in self.vertices:
            forward, scans = bfs(grid.out, vertex)
            self.scans += scans
            self.entries += len(forward)
            reverse = forward
            if grid.directed:
                reverse, scans = bfs(grid.back, vertex)
                self.scans += scans
                self.entries += len(reverse)
            self.tables.append((forward, reverse))

    def bound(self, u, t):
        best = 0
        for forward, reverse in self.tables:
            if u in forward and t in forward:
                best = max(best, forward[t]-forward[u])
            if u in reverse and t in reverse:
                best = max(best, reverse[u]-reverse[t])
        return best


@dataclass
class Result:
    distance: int | None
    path: list
    expanded: int
    edge_scans: int
    heap_pushes: int
    heap_pops: int
    stale_pops: int


def search(grid, start, target, heuristic):
    score = {start: 0}
    parent = {}
    queue = [(heuristic(start, target), 0, start)]
    expanded = scans = pops = stale = 0
    pushes = 1
    while queue:
        _, neg_g, u = heappop(queue)
        pops += 1
        cost = -neg_g
        if cost != score[u]:
            stale += 1
            continue
        if u == target:
            path = [u]
            while u != start:
                u = parent[u]
                path.append(u)
            return Result(cost, path[::-1], expanded, scans, pushes, pops, stale)
        expanded += 1
        for v in grid.out[u]:
            scans += 1
            candidate = cost+1
            if candidate < score.get(v, float("inf")):
                score[v], parent[v] = candidate, u
                pushes += 1
                heappush(queue, (candidate+heuristic(v, target), -candidate, v))
    return Result(None, [], expanded, scans, pushes, pops, stale)


def validate(grid, result, start, target, truth):
    if result.distance != truth:
        return False
    path = result.path
    if truth is None:
        return path == []
    return (len(path) == truth+1 and path[0] == start and path[-1] == target
            and all(v in grid.out[u] for u, v in zip(path, path[1:])))


def zero(u, v):
    return 0
