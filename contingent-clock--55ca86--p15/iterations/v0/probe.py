"""Unique-schedule indistinguishability test for one projector."""
from itertools import combinations
import json

def probe(offset):
    times = range(2, 7)
    conflicts = []
    for d, e in combinations(times, 2):
        for t in range(8):
            left = d if d <= t else None
            right = e if e <= t else None
            if left == right and ((d + offset == t) != (e + offset == t)):
                conflicts.append({"tick": t, "possible_ready_ticks": [d, e]})
                break
    return {"offset": offset, "clairvoyant_feasible": 5,
            "online": not conflicts, "conflicting_pairs": len(conflicts),
            "first": next(iter(conflicts), None)}

print(json.dumps([probe(k) for k in (1, 0, -1)], indent=2))
