"""Integer transportation bounds and one-cell minimax audit design."""
from dataclasses import dataclass
from fractions import Fraction
from collections import deque


class Infeasible(ValueError):
    """Valid constraints do not admit a complete joint table."""


@dataclass(frozen=True)
class Case:
    labels: tuple
    actual: tuple
    predicted: tuple
    low: tuple
    high: tuple

    def fix(self, row, col, count):
        k = len(self.labels)
        index = row * k + col
        if not self.low[index] <= count <= self.high[index]:
            raise Infeasible("audit count conflicts with declared limits")
        lo, hi = list(self.low), list(self.high)
        lo[index] = hi[index] = count
        return Case(self.labels, self.actual, self.predicted, tuple(lo), tuple(hi))


def integer(value):
    if type(value) is not int or value < 0:
        raise ValueError("counts must be nonnegative JSON integers")
    return value


def read_case(data):
    if not isinstance(data, dict) or set(data) - {"labels", "actual", "predicted", "cells"}:
        raise ValueError("expected a case with labels, actual, predicted, optional cells")
    labels = data.get("labels")
    if not isinstance(labels, list) or not labels or not all(isinstance(x,str) and x.strip() for x in labels):
        raise ValueError("labels must be a nonempty list of names")
    if len(set(labels)) != len(labels):
        raise ValueError("duplicate label")
    k = len(labels)
    margins = []
    for key in ("actual", "predicted"):
        v = data.get(key)
        if not isinstance(v, list) or len(v) != k:
            raise ValueError(f"{key} needs one count per label")
        margins.append(tuple(map(integer,v)))
    rows, cols = margins
    if sum(rows) != sum(cols) or not sum(rows):
        raise ValueError("margins need equal positive totals")
    lo, hi = [0]*(k*k), [min(r,c) for r in rows for c in cols]
    cells = data.get("cells", [])
    if not isinstance(cells, list):
        raise ValueError("cells must be a list")
    for cell in cells:
        if not isinstance(cell, dict) or set(cell) - {"actual","predicted","min","max"} or not {"min","max"}.intersection(cell):
            raise ValueError("cell needs actual, predicted, and min or max")
        if cell.get("actual") not in labels or cell.get("predicted") not in labels:
            raise ValueError("unknown cell label")
        index = k * labels.index(cell["actual"]) + labels.index(cell["predicted"])
        if "min" in cell:
            lo[index] = max(lo[index], integer(cell["min"]))
        if "max" in cell:
            hi[index] = min(hi[index], integer(cell["max"]))
        if lo[index] > hi[index]:
            raise Infeasible("cell bounds have empty intersection")
    return Case(tuple(labels), rows, cols, tuple(lo), tuple(hi))


@dataclass
class Arc:
    to: int
    back: int
    cap: int
    cost: int


def optimize(case, costs):
    """Minimize a linear cell cost by shortest augmenting residual paths."""
    k = len(case.labels)
    source, sink = 2*k, 2*k+1
    graph = [[] for _ in range(2*k+2)]

    def add(a, b, capacity, cost):
        forward = Arc(b, len(graph[b]), capacity, cost)
        backward = Arc(a, len(graph[a]), 0, -cost)
        graph[a].append(forward)
        graph[b].append(backward)
        return backward

    rows = [r-sum(case.low[i*k:(i+1)*k]) for i,r in enumerate(case.actual)]
    cols = [c-sum(case.low[j::k]) for j,c in enumerate(case.predicted)]
    if min(rows+cols) < 0:
        raise Infeasible("sum of cell lower bounds exceeds a margin")
    for i in range(k):
        add(source,i,rows[i],0)
        add(k+i,sink,cols[i],0)
    reverse = [add(z//k,k+z%k,hi-lo,cost) for z,(lo,hi,cost) in enumerate(zip(case.low,case.high,costs))]
    remaining = sum(rows)
    while remaining:
        # Negative reverse costs are essential when rerouting an earlier assignment.
        dist = [None]*len(graph)
        prev = [None]*len(graph)
        dist[source] = 0
        queue = deque([source])
        queued = {source}
        while queue:
            a = queue.popleft()
            queued.remove(a)
            for edge in graph[a]:
                b = edge.to
                if edge.cap and (dist[b] is None or dist[a]+edge.cost < dist[b]):
                    dist[b] = dist[a] + edge.cost
                    prev[b] = (a, edge)
                    if b not in queued:
                        queued.add(b)
                        queue.append(b)
        if prev[sink] is None:
            raise Infeasible(f"cell capacities leave {remaining} required matches unrouted")
        amount, node, path = remaining, sink, []
        while node != source:
            node, edge = prev[node]
            path.append(edge)
            amount = min(amount, edge.cap)
        for edge in path:
            edge.cap -= amount
            graph[edge.to][edge.back].cap += amount
        remaining -= amount
    return tuple(lo+arc.cap for lo,arc in zip(case.low, reverse))


def hits(table, k):
    return sum(table[::k+1])


def bounds(case):
    k = len(case.labels)
    diagonal = [int(i==j) for i in range(k) for j in range(k)]
    low = optimize(case, diagonal)
    high = optimize(case, [1-v for v in diagonal])
    return low, high


def scores(case):
    k = len(case.labels)
    n = sum(case.actual)
    pe = Fraction(sum(r*c for r,c in zip(case.actual,case.predicted)), n*n)
    endpoints = {}
    for key, table in zip(("minimum","maximum"), bounds(case)):
        success = hits(table,k)
        acc = Fraction(success,n)
        endpoints[key] = {
            "correct":success, "accuracy":str(acc),
            "kappa":str((acc-pe)/(1-pe)) if pe<1 else None,
            "table":[list(table[i:i+k]) for i in range(0,k*k,k)]
        }
    return {"labels":case.labels, "total":n, "chance_agreement":str(pe), **endpoints}


def cell_span(case, index):
    """The integer projection is contiguous, even if feasible hit counts have gaps."""
    select = [int(z == index) for z in range(len(case.low))]
    lower = optimize(case, select)[index]
    upper = optimize(case, [1-s for s in select])[index]
    return lower, upper


def audit(case):
    """Find the leftmost maximum of each discrete concave width function."""
    k = len(case.labels)
    candidates = []
    for i,row in enumerate(case.labels):
        for j,col in enumerate(case.labels):
            index = i*k+j
            low, high = cell_span(case, index)
            cache = {}

            def width(count):
                if count not in cache:
                    first,last = bounds(case.fix(i,j,count))
                    cache[count] = hits(last,k)-hits(first,k)
                return cache[count]

            left,right = low,high
            while left < right:
                mid = (left+right)//2
                if width(mid) < width(mid+1):
                    left = mid+1
                else:
                    right = mid
            candidates.append({"actual":row,"predicted":col,
                "worst_width":width(left),"possible_count_at_worst":left,
                "feasible_counts":[low,high]})
    best = min(item["worst_width"] for item in candidates)
    base = max(range(k), key=lambda i:min(case.actual[i],case.predicted[i]))
    diagonal = candidates[::k+1]
    span_base = max(diagonal, key=lambda c:c["feasible_counts"][1]-c["feasible_counts"][0])
    lo,hi = bounds(case)
    initial = hits(hi,k)-hits(lo,k)
    if initial == 0:
        action = "no_query_needed"
    elif best == initial:
        action = "no_guaranteed_gain"
    else:
        action = "query"
    best_cells = [c for c in candidates if c["worst_width"]==best]
    return {"action":action,"initial_width":initial,"guaranteed_reduction":initial-best,
            "recommended_cells":best_cells if action == "query" else [],"best_cells":best_cells,
            "max_diagonal_baseline":diagonal[base],"max_feasible_diagonal_span":span_base,
            "all_candidates":candidates}
