"""Small exact check, independent of the full planner."""
from fractions import Fraction as F
from itertools import product


def partitions(n, cap):
    if n == 0:
        yield ()
    for head in range(1, min(n, cap) + 1):
        for tail in partitions(n - head, cap):
            yield (head,) + tail


def enumeration(n, p, rho):
    transitions = ((1 - p * (1 - rho), p * (1 - rho)),
                   ((1 - p) * (1 - rho), p + (1 - p) * rho))
    for bits in product((0, 1), repeat=n):
        probability = (1 - p, p)[bits[0]]
        for left, right in zip(bits, bits[1:]):
            probability *= transitions[left][right]
        yield bits, probability


def cost_on_bits(plan, bits):
    count = 0
    offset = 0
    for size in plan:
        count += 1
        if size > 1 and sum(bits[offset:offset + size]):
            count += size
        offset += size
    return count


def run():
    n, cap, p, rho = 7, 4, F(1, 10), F(3, 4)
    patterns = list(enumeration(n, p, rho))
    assert sum(w for _, w in patterns) == 1
    costs = {}
    for plan in partitions(n, cap):
        oracle = sum(w * cost_on_bits(plan, bits) for bits, w in patterns)
        formula = sum(1 if k == 1 else 1 + k * (
            1 - (1 - p) * (1 - p * (1 - rho)) ** (k - 1)) for k in plan)
        assert oracle == formula
        costs[plan] = oracle
    best = min(costs.values())
    winners = sorted(plan for plan, cost in costs.items() if cost == best)
    print(f'n={n} cap={cap} p={p} rho={rho} patterns={len(patterns)} '
          f'ordered_partitions={len(costs)}')
    print(f'exact_best_calls={best} equivalent_optima={winners}')
    print('all expected costs matched the full labelled-bitstring enumeration')


if __name__ == '__main__':
    run()
