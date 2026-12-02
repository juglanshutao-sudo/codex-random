"""Hand-scale feasibility probe. Run directly with Python 3."""
from collections import Counter
from itertools import permutations

for other in ("BACD", "CDAB"):
    profile = ("ABCD", "ABCD", other, other)
    counts = [Counter() for _ in profile]
    for order in permutations(range(4)):
        free = set("ABCD")
        for agent in order:
            seat = next(item for item in profile[agent] if item in free)
            counts[agent][seat] += 1
            free.remove(seat)
    print(profile)
    print("numerators / 24 in A B C D order")
    for count in counts:
        print(*(count[seat] for seat in "ABCD"))
