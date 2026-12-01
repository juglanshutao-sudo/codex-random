"""Cold-cache pilot. Capacity 3 B, equal-score ties use least recent access."""
from fractions import Fraction

sizes = {"A": 1, "B": 2, "C": 1}

def pilot(trace, policy):
    cache = {}
    floor = Fraction(0)
    hits = 0
    for step, key in enumerate(trace):
        if key in cache:
            hits += sizes[key]
        else:
            while sum(sizes[k] for k in cache) + sizes[key] > 3:
                victim = min(cache, key=cache.get)
                floor, _ = cache.pop(victim)
        score = step if policy == "LRU" else floor + Fraction(1, sizes[key])
        cache[key] = (score, step)
    return hits

for trace, expected in [("ABCA", (0, 1)), ("ABCB", (2, 0))]:
    hits = tuple(pilot(trace, policy) for policy in ["LRU", "GD-Size(1)"])
    assert hits == expected
    print(f"{trace}: bytes requested={sum(sizes[k] for k in trace)} LRU hit bytes={hits[0]} GD hit bytes={hits[1]}")
