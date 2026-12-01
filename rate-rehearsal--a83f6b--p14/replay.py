"""Independent checker. Occupancies are derived from cumulative firing counts."""
from fractions import Fraction
from math import gcd
from model import MAX_PERIOD, canonical


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_walk(graph, walk):
    edges = {e.name: e for e in graph.channels}
    require(isinstance(walk, list) and 1 <= len(walk) <= 2 * len(graph.actors) + 1,
            "invalid contradiction walk length")
    first = prev = None
    product = Fraction(1)
    for item in walk:
        require(isinstance(item, list) and len(item) == 2, "invalid walk step")
        name, sign = item
        require(isinstance(name, str) and name in edges and type(sign) is int and sign in (-1, 1),
                "unknown channel or invalid walk direction")
        e = edges[name]
        src, dst, ratio = e.src, e.dst, Fraction(e.prod, e.cons)
        if sign < 0:
            src, dst, ratio = dst, src, 1 / ratio
        if first is None:
            first = src
        require(prev is None or prev == src, "disconnected walk steps")
        product *= ratio
        prev = dst
    require(first == prev and product != 1, "walk fails to prove a contradiction")
    return product


def check_counts(graph, counts):
    require(isinstance(counts, dict) and set(counts) == set(graph.actors), "expected actor counts")
    require(all(type(n) is int and n > 0 for n in counts.values()), "counts must be positive integers")
    require(sum(counts.values()) <= MAX_PERIOD, "period exceeds replay limit")
    components = [{a} for a in graph.actors]
    for e in graph.channels:
        require(counts[e.src] * e.prod == counts[e.dst] * e.cons, f"{e.name}: unbalanced")
        left = next(c for c in components if e.src in c)
        right = next(c for c in components if e.dst in c)
        if left is not right:
            left.update(right)
            components.remove(right)
    for component in components:
        require(gcd(*(counts[a] for a in component)) == 1, "non-primitive component counts")


def verify(graph, record, on_step=None):
    base = {"format", "graph", "status"}
    require(isinstance(record, dict) and record.get("format") == "rate-rehearsal/1",
            "unknown certificate format")
    require(record.get("graph") == graph.digest(), "certificate belongs to a different graph")
    status = record.get("status")
    if status == "inconsistent":
        require(record.keys() == base | {"walk"}, "unexpected conflict fields")
        check_walk(graph, record["walk"])
        return
    fields = {"repetitions", "firings", "marking", "peaks", "remaining", "shortages"}
    require(record.keys() == base | fields and status in ("periodic", "blocked"), "invalid result fields")
    counts = record["repetitions"]
    check_counts(graph, counts)
    firings = record["firings"]
    require(isinstance(firings, list) and len(firings) <= sum(counts.values()), "invalid firing sequence")
    times = dict.fromkeys(graph.actors, 0)
    marking = {e.name: e.initial for e in graph.channels}
    peaks = dict(marking)
    if on_step:
        on_step(0, None, marking)
    for index, actor in enumerate(firings, 1):
        require(isinstance(actor, str) and actor in counts and times[actor] < counts[actor],
                f"firing {index}: unknown actor or exhausted quota")
        for e in graph.channels:
            if e.dst == actor:
                require(marking[e.name] >= e.cons, f"firing {index}: insufficient {e.name}")
        times[actor] += 1
        for e in graph.channels:
            present = e.initial + times[e.src] * e.prod - times[e.dst] * e.cons
            marking[e.name] = present
            peaks[e.name] = max(peaks[e.name], present)
        if on_step:
            on_step(index, actor, marking)
    left = {a: counts[a] - times[a] for a in counts}
    missing = {}
    for a, n in left.items():
        if n:
            missing[a] = {e.name: e.cons - marking[e.name] for e in graph.channels
                          if e.dst == a and e.cons > marking[e.name]}
            require(missing[a], f"prefix stopped with enabled actor {a}")
    require((status == "blocked") == bool(missing), "incorrect termination status")
    for key, expected in [("peaks", peaks), ("marking", marking), ("remaining", left),
                          ("shortages", missing)]:
        require(canonical(record[key]) == canonical(expected), f"incorrect {key}")
    if status == "periodic":
        require(all(marking[e.name] == e.initial for e in graph.channels), "marking did not return")
