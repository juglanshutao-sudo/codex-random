"""Derive exact rates; construct a quota-bounded class-S schedule."""
from collections import deque
from fractions import Fraction
from math import gcd, lcm
from model import MAX_PERIOD


def root_path(actor, parents):
    path = []
    while actor in parents:
        actor, name, direction = parents[actor]
        path.append([name, direction])
    return path[::-1]


def balance(graph):
    links = {a: [] for a in graph.actors}
    for e in graph.channels:
        ratio = Fraction(e.prod, e.cons)
        links[e.src].append((e.dst, e.name, 1, ratio))
        links[e.dst].append((e.src, e.name, -1, 1 / ratio))
    counts = {}
    for root in graph.actors:
        if root in counts:
            continue
        ratios = {root: Fraction(1)}
        parents = {}
        queue = deque([root])
        while queue:
            src = queue.popleft()
            for dst, name, sign, ratio in links[src]:
                proposed = ratios[src] * ratio
                if dst not in ratios:
                    ratios[dst] = proposed
                    parents[dst] = (src, name, sign)
                    queue.append(dst)
                elif ratios[dst] != proposed:
                    back = [[n, -d] for n, d in reversed(root_path(dst, parents))]
                    walk = root_path(src, parents) + [[name, sign]] + back
                    return None, walk
        scale = lcm(*(v.denominator for v in ratios.values()))
        integers = {a: int(v * scale) for a, v in ratios.items()}
        common = gcd(*integers.values())
        counts.update({a: n // common for a, n in integers.items()})
    return counts, None


def analyze(graph):
    proof = {"format": "rate-rehearsal/1", "graph": graph.digest()}
    counts, walk = balance(graph)
    if walk:
        return {**proof, "status": "inconsistent", "walk": walk}
    if sum(counts.values()) > MAX_PERIOD:
        raise ValueError(f"analysis limit: primitive period exceeds {MAX_PERIOD} firings")
    inputs = {a: [] for a in graph.actors}
    outputs = {a: [] for a in graph.actors}
    for e in graph.channels:
        inputs[e.dst].append(e)
        outputs[e.src].append(e)
    left = counts.copy()
    marking = {e.name: e.initial for e in graph.channels}
    peaks = marking.copy()
    firings = []
    while len(firings) < sum(counts.values()):
        for actor in graph.actors:
            if left[actor] and all(marking[e.name] >= e.cons for e in inputs[actor]):
                break
        else:
            break
        for e in inputs[actor]:
            marking[e.name] -= e.cons
        for e in outputs[actor]:
            marking[e.name] += e.prod
            peaks[e.name] = max(peaks[e.name], marking[e.name])
        firings.append(actor)
        left[actor] -= 1
    shortages = {}
    for actor in graph.actors:
        if left[actor]:
            shortages[actor] = {e.name: e.cons - marking[e.name] for e in inputs[actor]
                                if e.cons > marking[e.name]}
    return {**proof, "status": "blocked" if shortages else "periodic",
            "repetitions": counts, "firings": firings, "marking": marking,
            "peaks": peaks, "remaining": left, "shortages": shortages}
