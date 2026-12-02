"""Tabular prime generation and ordered set-cover proof construction."""
from functools import cache

from problem import normalize


def prime_patterns(n, allowed):
    # A pair (bits, care) denotes words equal to bits in every cared position.
    frontier = {(r, 2**n - 1) for r in allowed}
    primes = set()
    while frontier:
        used, children = set(), set()
        for bits, care in frontier:
            for i in range(n):
                flag = 1 << i
                if care & flag and not bits & flag and (bits | flag, care) in frontier:
                    used.update(((bits, care), (bits | flag, care)))
                    children.add((bits, care ^ flag))
        primes.update(frontier - used)
        frontier = children
    for bits, care in primes:
        pattern = "".join("-" if not care & (1 << i) else str((bits >> i) & 1)
                          for i in reversed(range(n)))
        yield pattern, bits, care


def solve(source):
    problem = normalize(source)
    names, on = problem["variables"], problem["on"]
    chart = []
    for pattern, bits, care in sorted(prime_patterns(len(names), on + problem["dc"])):
        hits = [r for r in on if r & care == bits]
        if hits:
            price = problem["term_cost"] + sum(
                problem["literal_costs"][name][int(c)] for c, name in zip(pattern, names)
                if c != "-")
            chart.append({"cube": pattern, "on": hits, "cost": price})

    masks = [sum(1 << r for r in col["on"]) for col in chart]
    suffix = [0] * (len(chart) + 1)
    for i in reversed(range(len(chart))):
        suffix[i] = masks[i] | suffix[i + 1]

    table = {}
    # Every cover is one binary decision path. Avoid taking a positive-cost
    # prime that would add no new row; it cannot appear in a minimum.
    @cache
    def visit(i, need):
        if not need:
            price, count = 0, 1
        elif need & ~suffix[i]:
            price, count = None, 0
        else:
            options = []
            skip, ways = visit(i + 1, need)
            if skip is not None:
                options.append((skip, ways))
            if need & masks[i]:
                take, ways = visit(i + 1, need & ~masks[i])
                if take is not None:
                    options.append((take + chart[i]["cost"], ways))
            price = min((p for p, _ in options), default=None)
            count = sum(k for p, k in options if p == price)
        table[i, need] = [price, count]
        return price, count

    full = sum(1 << r for r in on)
    optimum, count = visit(0, full)
    witnesses = []

    def trace(i, need, chosen):
        if len(witnesses) == 2:
            return
        if not need:
            witnesses.append(list(chosen))
            return
        target = table[i, need][0]
        if table[i + 1, need][0] == target:
            trace(i + 1, need, chosen)
        if need & masks[i]:
            rest = need & ~masks[i]
            tail = table[i + 1, rest][0]
            if tail is not None and target == tail + chart[i]["cost"]:
                trace(i + 1, rest, chosen + [chart[i]["cube"]])

    trace(0, full, [])
    return {"format": "cover-clause/1", "problem": problem, "chart": chart,
            "states": [[i, need, *entry] for (i, need), entry in sorted(table.items())],
            "optimum": optimum, "count": count, "witnesses": witnesses}
