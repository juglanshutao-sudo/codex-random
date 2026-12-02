"""Gale–Ryser inequalities and greedy construction of a simple realization."""
import heapq
from collections import Counter
from itertools import accumulate

from problem import sides


def profile(left, right):
    # Capacity(k) - capacity(k-1) is the number of columns with degree >= k.
    histogram = Counter(right.values())
    available = len(right)
    capacity = 0
    ordered = sorted(left, key=lambda key: (-left[key], key))
    demand = accumulate(left[key] for key in ordered)
    for k, (key, total) in enumerate(zip(ordered, demand), start=1):
        available -= histogram[k-1]
        capacity += available
        yield key, k, total, capacity


def solve(problem):
    left, right = sides(problem)
    total_left, total_right = sum(left.values()), sum(right.values())
    if total_left != total_right:
        return dict(kind="unequal-totals", left_total=total_left, right_total=total_right)
    ordered = []
    for key, k, demand, capacity in profile(left, right):
        ordered.append(key)
        if demand > capacity:
            return dict(kind="prefix", k=k, vertices=ordered, demand=demand, capacity=capacity)
    remaining = [(-degree, key) for key, degree in right.items() if degree]
    heapq.heapify(remaining)
    edges = []
    for key in ordered:
        pending = []
        for _ in range(left[key]):
            degree, target = heapq.heappop(remaining)
            edges.append([key, target])
            if degree < -1:
                pending.append((degree + 1, target))
        for entry in pending:
            heapq.heappush(remaining, entry)
    return dict(kind="graph", edges=edges)
