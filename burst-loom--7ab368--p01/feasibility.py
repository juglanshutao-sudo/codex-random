"""V0: a deliberately small modular-collision counter, independent of the decoder."""
from collections import Counter

for distance in range(3, 13):
    remaining = []
    for start in range(24 - distance - 1):
        groups = Counter(t % 6 for offset in (0, distance)
                         for t in range(start + offset, start + offset + 2))
        remaining.append(sum(n for n in groups.values() if n > 1))
    print(distance, len(remaining), min(remaining), max(remaining), sep=",")
