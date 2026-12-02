"""Exact Wardrop shortcut-effect intervals as demand varies on a fixed network."""
import argparse
import json
from fractions import Fraction as F
from itertools import combinations

from court import paths, read_network, route_cost_terms, solve_linear, support_matrix, unpack


def nonnegative_range(inequalities, low, high):
    """Intersect the requested range with every affine inequality a + bD >= 0."""
    for a, b in inequalities:
        if b > 0:
            low = max(low, -a/b)
        elif b < 0:
            high = min(high, -a/b)
        elif a < 0:
            return None
        if low >= high:
            return None
    return low, high


def supported_costs(edges, source, sink, low, high):
    routes = paths(edges, source, sink)
    base, matrix = route_cost_terms(routes, edges, 1)
    bases = []
    for size in range(1, len(routes) + 1):
        for active in combinations(range(len(routes)), size):
            system = support_matrix(matrix, active)
            intercept = solve_linear(system, [-base[k] for k in active] + [0])
            if intercept is None:
                continue
            slope = solve_linear(system, [0] * size + [1])
            constraints = list(zip(intercept[:-1], slope[:-1]))
            for i in range(len(routes)):
                if i not in active:
                    offset = base[i] + sum(matrix[i][j] * intercept[k] for k, j in enumerate(active))
                    rate = sum(matrix[i][j] * slope[k] for k, j in enumerate(active))
                    constraints.append((offset-intercept[-1], rate-slope[-1]))
            interval = nonnegative_range(constraints, low, high)
            if interval:
                bases.append((*interval, intercept[-1], slope[-1]))
    return bases


def cost_line(bases, position):
    costs = {(a, b) for l, h, a, b in bases if l < position < h}
    if len(costs) != 1:
        raise ArithmeticError("missing or conflicting equilibrium cost certificate")
    return costs.pop()


def partition(doc, low, high):
    if not 0 < low < high:
        raise ValueError("require 0 < low < high")
    source, sink, _, shortcut, edges = unpack(doc)
    before = supported_costs([e for e in edges if e.name != shortcut], source, sink, low, high)
    after = supported_costs(edges, source, sink, low, high)
    breaks = sorted({low, high, *(v for basis in before + after for v in basis[:2])})
    result = []
    for start, end in zip(breaks, breaks[1:]):
        point = (start + end)/2
        a0, b0 = cost_line(before, point)
        a1, b1 = cost_line(after, point)
        a, b = a1-a0, b1-b0
        root = -a/b if b else None
        cuts = [start, root, end] if root is not None and start < root < end else [start, end]
        for l, h in zip(cuts, cuts[1:]):
            delta = a + b * (l+h)/2
            result.append(dict(low=l, high=h, delta_low=a+b*l, delta_high=a+b*h,
                               intercept=a, slope=b, interior="harm" if delta > 0 else
                               "benefit" if delta < 0 else "neutral"))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network")
    parser.add_argument("--low", default="1/8")
    parser.add_argument("--high", default="3")
    args = parser.parse_args()
    try:
        rows = partition(read_network(args.network), F(args.low), F(args.high))
        print(json.dumps(rows, indent=2, default=str))
    except (OSError, ValueError, ZeroDivisionError, ArithmeticError) as exc:
        parser.exit(2, f"regimes: {exc}\n")
