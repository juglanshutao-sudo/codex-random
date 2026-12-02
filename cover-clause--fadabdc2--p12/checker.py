"""Standalone proof replay. Imports no producer routines."""
from itertools import product

from problem import normalize


def fail(message):
    raise ValueError(message)


def evaluate(cubes, bits):
    return int(any(all(c == "-" or c == bit for c, bit in zip(pattern, bits))
                   for pattern in cubes))


def matches(problem, cubes):
    n = len(problem["variables"])
    if (type(cubes) is not list or
            any(type(c) is not str or len(c) != n or set(c) - set("01-") for c in cubes)):
        fail(f"expected an array of {n}-character cube strings using 0, 1 and -")
    for r in range(2**n):
        bits = format(r, f"0{n}b")
        expected = None if r in problem["dc"] else int(r in problem["on"])
        yield r, bits, expected, evaluate(cubes, bits)


def reconstruct(problem):
    names = problem["variables"]
    on, dc = set(problem["on"]), set(problem["dc"])
    legal = {}
    for chars in product("-01", repeat=len(names)):
        cube = "".join(chars)
        hits = {r for r, _, _, value in matches(problem, [cube]) if value}
        if hits & on and hits <= on | dc:
            legal[cube] = sorted(hits & on)
    chart = []
    for cube, rows in sorted(legal.items()):
        if any(cube[:i] + "-" + cube[i + 1:] in legal
               for i, c in enumerate(cube) if c != "-"):
            continue
        price = problem["term_cost"]
        for i, c in enumerate(cube):
            if c != "-":
                price += problem["literal_costs"][names[i]][int(c)]
        chart.append({"cube": cube, "on": rows, "cost": price})
    return chart


def equal_json(a, b):
    # bool, 1.0 and 1 compare equal in Python, but differ in this schema.
    if type(a) != type(b):
        return False
    if type(b) is list:
        return len(a) == len(b) and all(equal_json(x, y) for x, y in zip(a, b))
    if type(b) is dict:
        return a.keys() == b.keys() and all(equal_json(a[k], b[k]) for k in b)
    return a == b


def verify(source, proof):
    p = normalize(source)
    keys = {"format", "problem", "chart", "states", "optimum", "count", "witnesses"}
    if type(proof) is not dict or set(proof) != keys or proof["format"] != "cover-clause/1":
        fail("invalid certificate format")
    if not equal_json(proof["problem"], p):
        fail("certificate describes a different problem")
    chart = reconstruct(p)
    if not equal_json(chart, proof["chart"]):
        fail("prime chart differs from exhaustive ternary enumeration")
    claimed = {}
    if type(proof["states"]) is not list:
        fail("states must be an array")
    for row in proof["states"]:
        if type(row) is not list or len(row) != 4:
            fail("a proof state needs [index, remaining_mask, price, count]")
        i, mask, price, count = row
        if (type(i) is not int or not 0 <= i <= len(chart) or type(mask) is not int
                or not 0 <= mask < 1 << (2**len(p["variables"]))
                or (price is not None and (type(price) is not int or price < 0))
                or type(count) is not int or count < 0 or (i, mask) in claimed):
            fail("invalid or repeated proof state")
        claimed[i, mask] = price, count
    options = [(set(row["on"]), row["cost"]) for row in chart]
    required = set()
    def replay(i, need):
        key = (i, sum(2**r for r in need))
        if key not in claimed:
            fail(f"missing proof state {key}")
        if key in required:
            return claimed[key]
        required.add(key)
        if not need:
            actual = (0, 1)
        elif not need <= set().union(*(s for s, _ in options[i:])):
            actual = (None, 0)
        else:
            branches = [replay(i + 1, need)]
            hits, price = options[i]
            if hits & need:
                tail, ways = replay(i + 1, need - hits)
                if ways:
                    branches.append((price + tail, ways))
            prices = [x for x, ways in branches if ways]
            lowest = min(prices)
            actual = lowest, sum(ways for x, ways in branches if x == lowest)
        if actual != claimed[key]:
            fail(f"incorrect cost/count at state {key}; expected {actual}")
        return actual

    best, count = replay(0, set(p["on"]))
    if set(claimed) != required:
        fail("extraneous proof states")
    if not equal_json([proof["optimum"], proof["count"]], [best, count]):
        fail("reported optimum/count differs from proof root")
    examples = proof["witnesses"]
    if type(examples) is not list or len(examples) != min(count, 2):
        fail("wrong number of witness covers")
    costs = {row["cube"]: row["cost"] for row in chart}
    seen = set()
    for cubes in examples:
        for r, bits, expected, value in matches(p, cubes):
            if expected is not None and value != expected:
                fail(f"witness fails at minterm {r} ({bits}), expected {expected}, got {value}")
        if any(c not in costs for c in cubes) or sum(costs[c] for c in cubes) != best:
            fail("witness fails prime membership or optimum cost")
        key = tuple(sorted(cubes))
        if key in seen or len(key) != len(set(key)):
            fail("duplicate witness cover or term")
        seen.add(key)
    return best, count
