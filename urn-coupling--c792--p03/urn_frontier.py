"""Exact Pareto frontier of category agreement and scalar difference variance."""
from dataclasses import dataclass
from fractions import Fraction

from urn_model import metrics

ZERO = Fraction(0)
ONE = Fraction(1)


@dataclass
class Edge:
    target: int
    reverse: int
    capacity: Fraction
    cost: tuple


def add_edge(graph, source, target, capacity, cost):
    forward = Edge(target, len(graph[target]), capacity, cost)
    reverse = Edge(source, len(graph[source]), ZERO, (-cost[0], -cost[1]))
    graph[source].append(forward)
    graph[target].append(reverse)
    return forward


def augment(graph, source, sink, remaining):
    """Cheapest residual path under lexicographic costs, using Bellman–Ford."""
    distance = [None] * len(graph)
    previous = [None] * len(graph)
    distance[source] = (ZERO, ZERO)
    for _ in range(len(graph) - 1):
        changed = False
        for i, edges in enumerate(graph):
            if distance[i] is None:
                continue
            for edge in edges:
                if not edge.capacity:
                    continue
                candidate = (distance[i][0] + edge.cost[0], distance[i][1] + edge.cost[1])
                j = edge.target
                if distance[j] is None or candidate < distance[j]:
                    distance[j] = candidate
                    previous[j] = (i, edge)
                    changed = True
        if not changed:
            break
    if previous[sink] is None:
        raise ArithmeticError('internal error: unavailable transport path')
    path = []
    node = sink
    while node != source:
        node, edge = previous[node]
        path.append(edge)
    sent = min(remaining, *(edge.capacity for edge in path))
    for edge in path:
        edge.capacity -= sent
        graph[edge.target][edge.reverse].capacity += sent
    return sent


@dataclass
class Point:
    agreement: Fraction
    variance: Fraction
    joint: list

    def export(self):
        return dict(agreement=str(self.agreement), variance=str(self.variance),
                    joint=[list(map(str, row)) for row in self.joint])


def transport(case, slope=None):
    """slope=None maximizes agreement first. Otherwise minimize V−slope×agreement."""
    k = len(case.labels)
    source, sink = 2*k, 2*k+1
    graph = [[] for _ in range(2*k+2)]
    cells = {}
    for i, mass in enumerate(case.p):
        if mass:
            add_edge(graph, source, i, mass, (ZERO, ZERO))
    for j, mass in enumerate(case.q):
        if mass:
            add_edge(graph, k+j, sink, mass, (ZERO, ZERO))
    for i, x in enumerate(case.payoff):
        for j, y in enumerate(case.payoff):
            capacity = min(case.p[i], case.q[j])
            if capacity:
                squared = (x-y)**2
                matching = int(i==j)
                cost = (-matching, squared) if slope is None else (squared-slope*matching, -matching)
                cells[i,j] = add_edge(graph, i, k+j, capacity, cost)
    remaining = ONE
    while remaining:
        remaining -= augment(graph, source, sink, remaining)
    joint = [[ZERO]*k for _ in range(k)]
    for (i,j), edge in cells.items():
        joint[i][j] = graph[edge.target][edge.reverse].capacity
    m = metrics(case, joint)
    return Point(m['agreement'], m['variance'], joint)


def frontier(case):
    left = transport(case, ZERO)  # maximum agreement among global variance minima
    right = transport(case)      # minimum variance among agreement maxima
    vertices = {left.agreement: left, right.agreement: right}
    pending = [(left, right)] if left.agreement < right.agreement else []
    while pending:
        a, b = pending.pop()
        slope = (b.variance-a.variance) / (b.agreement-a.agreement)
        support = transport(case, slope)
        chord_height = a.variance + slope*(support.agreement-a.agreement)
        if support.variance < chord_height:
            vertices[support.agreement] = support
            pending.extend([(a, support), (support, b)])
    return [vertices[a] for a in sorted(vertices)]


def at_least(points, threshold):
    """Minimum variance with agreement ≥ threshold, returning a witness joint law."""
    if not 0 <= threshold <= points[-1].agreement:
        raise ValueError(f'agreement threshold must lie in [0, {points[-1].agreement}]')
    if threshold <= points[0].agreement:
        return points[0]
    for left, right in zip(points, points[1:]):
        if threshold <= right.agreement:
            weight = (threshold-left.agreement) / (right.agreement-left.agreement)
            joint = [[a + weight*(b-a) for a,b in zip(r,s)] for r,s in zip(left.joint,right.joint)]
            return Point(threshold, left.variance+weight*(right.variance-left.variance), joint)
    raise ArithmeticError('internal error: missing frontier segment')
