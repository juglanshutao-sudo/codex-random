"""Self-organizing lists with sticky stationary requests. Standard library only."""
from collections import deque
from fractions import Fraction as F
from functools import reduce
from math import gcd, lcm


def normalized(weights):
    values = [F(w) for w in weights]
    if not values or min(values) < 0 or not any(values):
        raise ValueError("weights must be nonnegative with positive sum")
    scale = lcm(*(x.denominator for x in values))
    integers = [int(x * scale) for x in values]
    divisor = reduce(gcd, integers)
    return tuple(x // divisor for x in integers)


def advance(order, symbol, rule):
    index = order.index(symbol)
    if index == 0:
        return order, 1
    if rule == "mtf":
        return (symbol,) + order[:index] + order[index+1:], index + 1
    if rule == "transpose":
        return order[:index-1] + (symbol, order[index-1]) + order[index+1:], index + 1
    raise ValueError(rule)


class Chain:
    """Index reachable post-request states. Each edge has an integer multiplicity."""
    def __init__(self, weights, rho, initial, rule):
        total = sum(weights)
        self.denominator = total * rho.denominator
        self.start_denominator = total
        first = [(advance(initial, x, rule), x, w) for x, w in enumerate(weights) if w]
        states = [(order, x) for (order, _), x, _ in first]
        ids = {state: i for i, state in enumerate(states)}
        self.first = [w for _, _, w in first]
        self.first_cost = sum(cost*w for (_, cost), _, w in first)
        self.edges = []
        pending = deque(states)
        while pending:
            order, prev = pending.popleft()
            edges = []
            for x, w in enumerate(weights):
                count = (rho.denominator-rho.numerator)*w
                if x == prev:
                    count += rho.numerator * total
                if not count:
                    continue
                new_order, cost = advance(order, x, rule)
                state = new_order, x
                if state not in ids:
                    ids[state] = len(ids)
                    pending.append(state)
                edges.append((ids[state], count, cost))
            self.edges.append(edges)
        self.first.extend([0] * (len(ids)-len(self.first)))

    def costs(self, steps):
        mass = self.first.copy()
        denominator = self.start_denominator
        yield F(self.first_cost, denominator)
        for _ in range(1, steps):
            next_mass = [0] * len(mass)
            total_cost = 0
            for source, probability in enumerate(mass):
                if probability:
                    for target, weight, cost in self.edges[source]:
                        flow = probability * weight
                        next_mass[target] += flow
                        total_cost += flow * cost
            mass = next_mass
            denominator *= self.denominator
            yield F(total_cost, denominator)

    def stationary_cost(self):
        """Solve normalized balance equations on reachable states for rho < 1."""
        n = len(self.edges)
        matrix = [[F(i == j) for j in range(n)] + [F(0)] for i in range(n)]
        rewards = []
        for source, edges in enumerate(self.edges):
            rewards.append(sum(F(w*c, self.denominator) for _, w, c in edges))
            for target, weight, _ in edges:
                matrix[target][source] -= F(weight, self.denominator)
        matrix[-1] = [F(1)] * (n+1)
        for col in range(n):
            pivot = next(i for i in range(col, n) if matrix[i][col])
            matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
            divisor = matrix[col][col]
            matrix[col] = [v / divisor for v in matrix[col]]
            for i in range(n):
                if i != col and matrix[i][col]:
                    factor = matrix[i][col]
                    matrix[i] = [a-factor*b for a, b in zip(matrix[i], matrix[col])]
        return sum(row[-1] * reward for row, reward in zip(matrix, rewards))


def finite(weights, rho, initial, steps, include_limit=False):
    curves, limits = {}, {}
    for rule in ("mtf", "transpose"):
        chain = Chain(weights, rho, initial, rule)
        curves[rule] = list(chain.costs(steps))
        if include_limit:
            limits[rule] = F(1) if rho == 1 else chain.stationary_cost()
    return curves, limits


def mean_gap(weights, rho, initial, steps):
    curves, _ = finite(weights, rho, initial, steps)
    return (sum(curves["mtf"]) - sum(curves["transpose"])) / steps


def simulate(weights, rho, initial, steps, rng):
    """Use integer draws so zero weights and endpoint probabilities are exact."""
    from itertools import accumulate
    from bisect import bisect_right

    cumulative = list(accumulate(weights))
    order_m = order_t = initial
    sorted_order = sorted(range(len(weights)), key=lambda i: -weights[i])
    rank = {x: i+1 for i, x in enumerate(sorted_order)}
    totals = [0, 0, 0]
    counts = [0] * len(weights)
    repeats = 0
    trace = []
    prev = None
    for _ in range(steps):
        if prev is None or rng.randrange(rho.denominator) >= rho.numerator:
            symbol = bisect_right(cumulative, rng.randrange(cumulative[-1]))
        else:
            symbol = prev
        repeats += symbol == prev
        counts[symbol] += 1
        order_m, m = advance(order_m, symbol, "mtf")
        order_t, t = advance(order_t, symbol, "transpose")
        static = rank[symbol]
        trace.append((symbol, m, t, static))
        totals[0] += m
        totals[1] += t
        totals[2] += static
        prev = symbol
    return totals, counts, repeats, trace
