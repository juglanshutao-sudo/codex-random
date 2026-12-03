"""Exact structural connectivity for small undirected habitat trees."""

from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from itertools import combinations


@dataclass(frozen=True)
class Barrier:
    name: str
    a: int
    b: int
    passage: Fraction
    cost: int


@dataclass(frozen=True)
class River:
    names: tuple
    weights: tuple
    edges: tuple

    def adjacent(self):
        graph = [[] for _ in self.weights]
        for e, barrier in enumerate(self.edges):
            graph[barrier.a].append((barrier.b, e))
            graph[barrier.b].append((barrier.a, e))
        return graph

    def cost(self, mask):
        return sum(e.cost for i, e in enumerate(self.edges) if mask & (1 << i))

    def ids(self, mask):
        return [e.name for i, e in enumerate(self.edges) if mask & (1 << i)]

    def index(self, total):
        return Fraction(100 * total, sum(self.weights) ** 2)


@dataclass(frozen=True)
class State:
    cost: int
    mass: Fraction
    total: Fraction
    mask: int


def frontier(states):
    """A cheaper state with both statistics at least as large can replace this one."""
    kept = []
    for state in sorted(states, key=lambda s: (s.cost, -s.mass, -s.total, s.mask)):
        if any(k.mass >= state.mass and k.total >= state.total for k in kept):
            continue
        kept.append(state)
    return kept


def root_states(river, budget):
    graph = river.adjacent()

    def solve(node, parent):
        weight = river.weights[node]
        states = [State(0, weight, weight * weight, 0)]
        for child, edge_id in graph[node]:
            if child == parent:
                continue
            children = solve(child, node)
            edge = river.edges[edge_id]
            options = [(0, edge.passage, 0)]
            if edge.passage < 1 and edge.cost <= budget:
                options.append((edge.cost, 1, 1 << edge_id))
            merged = []
            for left in states:
                for right in children:
                    for extra, passage, bit in options:
                        cost = left.cost + right.cost + extra
                        if cost > budget:
                            continue
                        mass = passage * right.mass
                        total = left.total + right.total + 2 * left.mass * mass
                        merged.append(State(cost, left.mass + mass, total,
                                            left.mask | right.mask | bit))
            states = frontier(merged)
        return states

    return solve(0, -1)


def optimize(river, budget):
    return max(root_states(river, budget), key=lambda s: (s.total, -s.cost, -s.mask))


def budget_curve(river, ceiling):
    """Strictly improving index values, with the minimum budget for each step."""
    best = None
    for state in sorted(root_states(river, ceiling), key=lambda s: (s.cost, -s.total, s.mask)):
        if best is None or state.total > best:
            yield state
            best = state.total


def path_scorer(river):
    """Independently sum products over unique unordered paths, counting both directions."""
    graph = river.adjacent()
    terms = []
    for start in range(len(graph)):
        stack = [(start, -1, ())]
        while stack:
            node, parent, path = stack.pop()
            if node > start:
                terms.append((2 * river.weights[start] * river.weights[node], path))
            for other, edge_id in graph[node]:
                if other != parent:
                    stack.append((other, node, path + (edge_id,)))
    diagonal = sum(w * w for w in river.weights)

    @cache
    def score(mask):
        total = diagonal
        for weight, path in terms:
            term = weight
            for edge_id in path:
                if not mask & (1 << edge_id):
                    term *= river.edges[edge_id].passage
                    if not term:
                        break
            total += term
        return total

    return score


def greedy(river, budget, score):
    mask, spend = 0, 0
    trace = []
    while True:
        candidates = []
        for i, edge in enumerate(river.edges):
            bit = 1 << i
            if mask & bit or spend + edge.cost > budget:
                continue
            gain = score(mask | bit) - score(mask)
            if gain > 0:
                candidates.append((Fraction(gain, edge.cost), edge.name, i, gain))
        if not candidates:
            break
        _, _, i, gain = min(candidates, key=lambda c: (-c[0], c[1]))
        mask |= 1 << i
        spend += river.edges[i].cost
        trace.append((i, gain))
    return mask, trace


def exhaustive(river, budget, score):
    best = (score(0), 0, 0)
    indices = range(len(river.edges))
    for count in range(1, len(river.edges) + 1):
        for selected in combinations(indices, count):
            cost = sum(river.edges[i].cost for i in selected)
            if cost <= budget:
                mask = sum(1 << i for i in selected)
                best = max(best, (score(mask), -cost, -mask))
    return best[0], -best[2]
