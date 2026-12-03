"""Compare all selectable labelled preimages against direct simulation."""
from itertools import product
from collections import defaultdict
from oracle import replay
from ring import query

checked = 0
for n in range(1, 8):
    for rule in (0, 18, 30, 45, 73, 90, 110, 150, 204, 255):
        buckets = defaultdict(set)
        for symbols in product("01", repeat=n):
            candidate = "".join(symbols)
            buckets[replay(rule, candidate)].add(candidate)
        for target, expected in buckets.items():
            selected = {query(rule, target, index=i)["witness"] for i in range(len(expected))}
            assert selected == expected, (rule, target)
            checked += len(expected)
print(f"{checked} labelled preimages recovered without repetition across ten rules and n=1..7.")
