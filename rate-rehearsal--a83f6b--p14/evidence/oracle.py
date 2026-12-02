"""Exhaustive two-actor reference: bounded integer search and all firing orders."""
from collections import deque
from itertools import product
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import parse
from engine import analyze
from replay import verify


def exhaustive(p, c, r, s, m, n):
    # Rates are at most three; the two-variable primitive solution fits in [1,3]^2.
    qs = [(a, b) for a in range(1, 4) for b in range(1, 4) if p*a == c*b and s*a == r*b]
    if not qs:
        return "inconsistent", None
    qa, qb = min(qs, key=sum)
    # Enumerate every admissible count pair; equal counts imply equal queue marking.
    queue = deque([(0, 0)])
    seen = set(queue)
    while queue:
        a, b = queue.popleft()
        if (a, b) == (qa, qb):
            return "periodic", (qa, qb)
        choices = []
        if a < qa and n + r*b - s*a >= s:
            choices.append((a+1, b))
        if b < qb and m + p*a - c*b >= c:
            choices.append((a, b+1))
        for nxt in choices:
            if nxt not in seen:
                queue.append(nxt)
                seen.add(nxt)
    return "blocked", (qa, qb)


def run():
    counts = dict.fromkeys(("periodic", "blocked", "inconsistent"), 0)
    for p, c, r, s in product(range(1, 4), repeat=4):
        for m, n in product(range(4), repeat=2):
            expected, q = exhaustive(p, c, r, s, m, n)
            channels = [dict(name="x", src="A", dst="B", prod=p, cons=c, initial=m),
                        dict(name="y", src="B", dst="A", prod=r, cons=s, initial=n)]
            for order in (["A", "B"], ["B", "A"]):
                graph = parse(dict(actors=order, channels=channels))
                report = analyze(graph)
                assert report["status"] == expected, (channels, order, report)
                if q:
                    assert report["repetitions"] == dict(zip(("A", "B"), q))
                verify(graph, report)
                counts[expected] += 1
    return {"method": "bounded integer search + exhaustive legal firing orders",
            "graphs": sum(counts.values()) // 2, "priority_orders_per_graph": 2,
            "matched": counts}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
