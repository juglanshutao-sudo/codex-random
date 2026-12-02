"""Unpruned reference over all words with stipulated actor multiplicities."""
from itertools import product
from math import gcd
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import parse
from replay import verify
from storage import minimize


def words(left, prefix=()):
    if not any(left):
        yield prefix
        return
    for index, n in enumerate(left):
        if n:
            next_left = list(left)
            next_left[index] -= 1
            yield from words(next_left, prefix + (index,))


def capacity(order, edges):
    times = [0, 0, 0]
    maxima = [initial for src, dst, p, c, initial in edges]
    for actor in order:
        for src, dst, p, c, initial in edges:
            before = initial + times[src] * p - times[dst] * c
            if dst == actor and before < c:
                return None
        times[actor] += 1
        for i, (src, dst, p, c, initial) in enumerate(edges):
            after = initial + times[src] * p - times[dst] * c
            maxima[i] = max(maxima[i], after)
    return sum(maxima)


def run():
    results = dict(graphs=0, words_checked=0, valid_words=0, blocked=0,
                   exact_matches=0, improved_over_priority=0, bounded_intervals_checked=0)
    for q in [(1,1,1), (2,1,2), (3,2,1), (2,3,2), (1,2,3), (3,1,2)]:
        orders = list(words(q))
        for shape, seeds in product(["chain", "ring", "parallel+self"], product([0, 2], repeat=3)):
            pairs = [(0,1), (1,2)]
            if shape == "ring":
                pairs += [(2,0)]
            if shape == "parallel+self":
                pairs += [(0,1), (2,2)]
            edges = []
            rows = []
            for i, (src, dst) in enumerate(pairs):
                common = gcd(q[src], q[dst])
                p, c = q[dst] // common, q[src] // common
                initial = seeds[i % len(seeds)]
                edges.append((src, dst, p, c, initial))
                rows.append(dict(name=f"e{i}", src="ABC"[src], dst="ABC"[dst],
                                 prod=p, cons=c, initial=initial))
            graph = parse(dict(actors=list("ABC"), channels=rows))
            costs = [value for word in orders if (value := capacity(word, edges)) is not None]
            proof, stats = minimize(graph)
            verify(graph, proof)
            results["graphs"] += 1
            results["words_checked"] += len(orders)
            results["valid_words"] += len(costs)
            if not costs:
                assert stats["status"] == "no_period" and proof["status"] == "blocked"
                results["blocked"] += 1
                continue
            optimum = min(costs)
            assert stats["status"] == "exact" and stats["lower"] == stats["upper"] == optimum
            assert sum(proof["peaks"].values()) == optimum
            results["exact_matches"] += 1
            results["improved_over_priority"] += optimum < stats["priority_slots"]
            for budget in (1, 4):
                incumbent, bounded = minimize(graph, budget)
                verify(graph, incumbent)
                assert bounded["lower"] <= optimum <= bounded["upper"] == sum(incumbent["peaks"].values())
                results["bounded_intervals_checked"] += 1
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
