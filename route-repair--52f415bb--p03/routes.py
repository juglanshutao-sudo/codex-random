"""Shortest paths on undirected positive-integer four-neighbour grids."""
from dataclasses import dataclass
from heapq import heappop, heappush
from math import inf


@dataclass
class Answer:
    cost: int | None
    path: list
    valid_pops: int
    stale_pops: int


def distance(a, b, width):
    ax, ay = a % width, a // width
    bx, by = b % width, b // width
    return abs(ax - bx) + abs(ay - by)


class Grid:
    def __init__(self, spec):
        self.width, self.height = spec['width'], spec['height']
        if any(type(n) is not int or n < 1 for n in (self.width, self.height)):
            raise ValueError('width and height must be positive integers')
        self.size = self.width * self.height
        self.start, self.goal = spec['start'], spec['goal']
        self.check_vertex(self.start)
        self.check_vertex(self.goal)
        self.adj = [{} for _ in range(self.size)]
        self.apply(spec['edges'])

    def check_vertex(self, vertex):
        if type(vertex) is not int or not 0 <= vertex < self.size:
            raise ValueError(f'invalid vertex {vertex}')

    def apply(self, updates):
        touched = set()
        seen = set()
        for a, b, weight in updates:
            self.check_vertex(a)
            self.check_vertex(b)
            if distance(a, b, self.width) != 1:
                raise ValueError(f'non-adjacent vertices {a},{b}')
            edge = min(a, b), max(a, b)
            if edge in seen:
                raise ValueError(f'duplicate edge {edge} in one update')
            if weight is not None and (type(weight) is not int or weight < 1):
                raise ValueError('weight must be a positive integer or null')
            seen.add(edge)
        changed_edges = set()
        for a, b, weight in updates:
            if self.adj[a].get(b) == weight:
                continue
            changed_edges.add((min(a, b), max(a, b)))
            touched.update((a, b))
            if weight is None:
                del self.adj[a][b]
                del self.adj[b][a]
            else:
                self.adj[a][b] = self.adj[b][a] = weight
        self.changed_edges = changed_edges
        return sorted(touched)


def path_from_parent(parent, start, goal):
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    return path[::-1]


def dijkstra(graph):
    """Label-setting oracle using a plain heap of candidate edges."""
    done, parent = {}, {}
    # Entries carry predecessor; settle once, even if candidates were duplicated.
    candidates = [(0, graph.start, graph.start)]
    valid = stale = 0
    while candidates:
        cost, vertex, previous = heappop(candidates)
        if vertex in done:
            stale += 1
            continue
        valid += 1
        done[vertex] = cost
        parent[vertex] = previous
        if vertex == graph.goal:
            return Answer(cost, path_from_parent(parent, graph.start, vertex), valid, stale)
        for neighbor, weight in graph.adj[vertex].items():
            if neighbor not in done:
                heappush(candidates, (cost + weight, neighbor, vertex))
    return Answer(None, [], valid, stale)


def astar(graph, high_g=False):
    start, goal = graph.start, graph.goal
    best, parent = {start: 0}, {}
    heap = [(distance(start, goal, graph.width), 0, start)]
    valid = stale = 0
    while heap:
        _, tie, vertex = heappop(heap)
        cost = -tie if high_g else tie
        if cost != best[vertex]:
            stale += 1
            continue
        valid += 1
        if vertex == goal:
            return Answer(cost, path_from_parent(parent, start, goal), valid, stale)
        for neighbor, weight in graph.adj[vertex].items():
            total = cost + weight
            if total < best.get(neighbor, inf):
                best[neighbor] = total
                parent[neighbor] = vertex
                priority = total + distance(neighbor, goal, graph.width)
                heappush(heap, (priority, -total if high_g else total, neighbor))
    return Answer(None, [], valid, stale)


class LPA:
    def __init__(self, graph, heuristic=True):
        self.graph = graph
        self.g = [inf] * graph.size
        self.rhs = [inf] * graph.size
        self.rhs[graph.start] = 0
        self.h = [distance(v, graph.goal, graph.width) if heuristic else 0
                  for v in range(graph.size)]
        self.heap = []
        self.active = {}
        self.serial = 0
        self.update(graph.start)

    def key(self, vertex):
        lower = min(self.g[vertex], self.rhs[vertex])
        return lower + self.h[vertex], lower

    def update(self, vertex):
        if vertex != self.graph.start:
            self.rhs[vertex] = min((self.g[n] + w for n, w in
                                    self.graph.adj[vertex].items()), default=inf)
        current = self.active.get(vertex)
        if self.g[vertex] == self.rhs[vertex]:
            self.active.pop(vertex, None)
            return
        key = self.key(vertex)
        if current and current[:2] == key:
            return
        self.serial += 1
        entry = (*key, vertex, self.serial)
        self.active[vertex] = entry
        heappush(self.heap, entry)

    def run(self, touched):
        for vertex in touched:
            self.update(vertex)
        goal = self.graph.goal
        valid = stale = 0
        while self.heap:
            top = self.heap[0]
            vertex = top[2]
            if self.active.get(vertex) != top:
                heappop(self.heap)
                stale += 1
                continue
            if top[:2] >= self.key(goal) and self.g[goal] == self.rhs[goal]:
                break
            heappop(self.heap)
            del self.active[vertex]
            valid += 1
            if self.g[vertex] > self.rhs[vertex]:
                self.g[vertex] = self.rhs[vertex]
            else:
                self.g[vertex] = inf
                self.update(vertex)
            for neighbor in self.graph.adj[vertex]:
                self.update(neighbor)
        if self.g[goal] == inf:
            return Answer(None, [], valid, stale)
        path = [goal]
        while path[-1] != self.graph.start:
            vertex = path[-1]
            # Positive costs strictly decrease the predecessor g-value.
            path.append(min(n for n, w in self.graph.adj[vertex].items()
                            if self.g[n] + w == self.g[vertex]))
        return Answer(self.g[goal], path[::-1], valid, stale)


def validate_path(graph, answer):
    if answer.cost is None:
        if answer.path:
            raise AssertionError('unreachable with nonempty path')
        return
    path = answer.path
    if not path or path[0] != graph.start or path[-1] != graph.goal:
        raise AssertionError('wrong path endpoints')
    if len(set(path)) != len(path):
        raise AssertionError('cyclic witness')
    total = sum(graph.adj[a][b] for a, b in zip(path, path[1:]))
    if total != answer.cost:
        raise AssertionError(f'witness cost {total} differs from {answer.cost}')
