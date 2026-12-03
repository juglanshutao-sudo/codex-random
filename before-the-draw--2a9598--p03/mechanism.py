"""Exact one-sided assignment with strict, complete rankings and unit demands."""
from collections import Counter, deque
from fractions import Fraction
from itertools import permutations
from math import factorial


def parse(rows):
    n = len(rows)
    if not 2 <= n <= 7:
        raise ValueError("请给出 2 至 7 个人的偏好，每人一行。")
    labels = "ABCDEFG"[:n]
    for i, row in enumerate(rows, start=1):
        if sorted(row) != list(labels):
            raise ValueError(f"第 {i} 行必须恰好包含 {labels} 各一次。")
    return tuple(tuple(labels.index(x) for x in row) for row in rows)


def empty(n):
    return [[0 for _ in range(n)] for _ in range(n)]


def random_priority(profile):
    n = len(profile)
    counts = empty(n)
    for order in permutations(range(n)):
        free = set(range(n))
        for i in order:
            seat = next(x for x in profile[i] if x in free)
            counts[i][seat] += 1
            free.remove(seat)
    return [[Fraction(x, factorial(n)) for x in row] for row in counts]


def eating(profile):
    n = len(profile)
    stock = [Fraction(1) for _ in profile]
    shares = empty(n)
    clock = Fraction(0)
    events = []
    while clock < 1:
        active = [next(x for x in row if stock[x]) for row in profile]
        rates = Counter(active)
        duration = min(stock[x] / rate for x, rate in rates.items())
        for i, x in enumerate(active):
            shares[i][x] += duration
        for x, rate in rates.items():
            stock[x] -= duration * rate
        events.append((clock, clock + duration, active, sorted(x for x in rates if stock[x] == 0)))
        clock += duration
    return shares, events


def validate(shares):
    if (any(min(row) < 0 or sum(row) != 1 for row in shares)
            or any(sum(column) != 1 for column in zip(*shares))):
        raise ValueError("概率矩阵不满足非负性或行列守恒。")


def prefix(values, ranking):
    total = 0
    for x in ranking:
        total += values[x]
        yield total


def compare_assignments(profile, ps, rsd):
    """Compare a specific candidate (PS) to RSD at every own-ranking cutoff."""
    differences = [[a-b for a, b in zip(prefix(p, rank), prefix(r, rank))]
                   for rank, p, r in zip(profile, ps, rsd)]
    positive = any(max(row) > 0 for row in differences)
    negative = any(min(row) < 0 for row in differences)
    if positive and negative:
        relation = "incomparable"
    elif positive:
        relation = "ps_dominates"
    elif negative:
        relation = "rsd_dominates"
    else:
        relation = "equal"
    return relation, differences


def envy(profile, shares):
    """An earlier cutoff at which another row has higher probability disproves SD-no-envy."""
    violations = []
    for i, rank in enumerate(profile):
        own = list(prefix(shares[i], rank))
        for j, row in enumerate(shares):
            if i == j:
                continue
            for k, other in enumerate(prefix(row, rank)):
                if other > own[k]:
                    violations.append((i, j, k+1, other - own[k]))
    return violations


def trade_graph(profile, shares):
    # Each edge records one eligible donor of 'source' who prefers 'target'.
    edges = [{} for _ in profile]
    for i, ranking in enumerate(profile):
        for k, source in enumerate(ranking):
            if shares[i][source]:
                for target in ranking[:k]:
                    edges[source].setdefault(target, i)
    return edges


def cycle_certificate(profile, shares):
    edges = trade_graph(profile, shares)
    for start in range(len(edges)):
        paths = deque([(start, [])])
        visited = {start}
        while paths:
            source, path = paths.popleft()
            for target, i in sorted(edges[source].items()):
                extended = path + [(i, source, target)]
                if target == start:
                    return extended
                if target not in visited:
                    visited.add(target)
                    paths.append((target, extended))
    return []


def exchange(profile, shares, cycle):
    if not cycle:
        raise ValueError("交易需要至少一条边。")
    if len({s for _, s, _ in cycle}) != len(cycle):
        raise ValueError("交易环包含重复席位。")
    for k, (i, s, t) in enumerate(cycle):
        if cycle[(k + 1) % len(cycle)][1] != t or profile[i].index(t) >= profile[i].index(s):
            raise ValueError("交易边未首尾相接或方向与偏好不一致。")
    delta = min(shares[i][s] for i, s, _ in cycle)
    if delta <= 0:
        raise ValueError("交易环包含无持有量的席位。")
    result = [list(row) for row in shares]
    for i, s, t in cycle:
        result[i][s] -= delta
        result[i][t] += delta
    validate(result)
    gains = [[b - a for a, b in zip(prefix(old, rank), prefix(new, rank))]
             for old, new, rank in zip(shares, result, profile)]
    if any(min(row) < 0 for row in gains) or not any(max(row) > 0 for row in gains):
        raise ValueError("交易未通过逐人、逐阈值改善校验。")
    return delta, result, gains
