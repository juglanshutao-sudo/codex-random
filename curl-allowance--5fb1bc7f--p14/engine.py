"""Batch-specific empirical envelopes and exact finite-bin feasibility."""
from math import pi


def annulus(diameter, core):
    return pi * (diameter * diameter - core * core) / 4


def fill_bounds(samples, thickness, core):
    """Envelope of per-sample corner bounds. Validation occurs at the input boundary."""
    pairs = [(s["length"][0] * thickness[0] / annulus(s["release"][1], core),
              s["length"][1] * thickness[1] / annulus(s["release"][0], core))
             for s in samples]
    return min(low for low, _ in pairs), max(high for _, high in pairs)


def predicted(fill, diameter, thickness, core):
    return (fill[0] * annulus(diameter[0], core) / thickness[1],
            fill[1] * annulus(diameter[1], core) / thickness[0])


def pack(items, stocks, limit=100000):
    """Integer lengths only. Prove infeasibility or return a complete assignment."""
    items = sorted(items, key=lambda a: (-a[1], a[0]))
    ids = [i for i, _ in stocks]
    capacity = [n for _, n in stocks]
    total = sum(n for _, n in items)
    if items and items[0][1] > max(capacity, default=0):
        return dict(status="impossible", reason="longest", item=items[0][0],
                    required=items[0][1], maximum=max(capacity, default=0))
    if total > sum(capacity):
        return dict(status="impossible", reason="total", required=total, available=sum(capacity))
    # If m items measure at least k, each stock can hold at most floor(C / k) of them.
    for k in sorted({n for _, n in items}, reverse=True):
        m = sum(n >= k for _, n in items)
        slots = sum(n // k for n in capacity)
        if m > slots:
            return dict(status="impossible", reason="slots", threshold=k, count=m, slots=slots)

    failed, cuts = set(), [[] for _ in stocks]
    nodes = 0

    def visit(index):
        nonlocal nodes
        if index == len(items):
            return True
        state = (index, tuple(sorted(capacity)))
        if state in failed:
            return False
        if nodes >= limit:
            raise TimeoutError
        nodes += 1
        name, cost = items[index]
        seen = set()
        for j in sorted(range(len(stocks)), key=lambda x: capacity[x]):
            free = capacity[j]
            if free < cost or free in seen:
                continue
            seen.add(free)
            capacity[j] -= cost
            cuts[j].append(name)
            if visit(index + 1):
                return True
            cuts[j].pop()
            capacity[j] += cost
        failed.add(state)
        return False

    try:
        found = visit(0)
    except TimeoutError:
        return dict(status="undecided", reason="search_limit", nodes=nodes)
    if found:
        return dict(status="packed", nodes=nodes, stocks=[
            dict(id=i, units=row, remaining=cap) for i, row, cap in zip(ids, cuts, capacity)])
    return dict(status="impossible", reason="exhausted", nodes=nodes)
