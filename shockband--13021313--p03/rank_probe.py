"""Feasibility probe: exact null coverage by enumeration of unordered scores."""
from itertools import permutations
from math import ceil

def probe():
    previous = 4
    target = .8
    rank = ceil((previous + 1) * target)
    hits = sum(row[-1] <= sorted(row[:-1])[rank - 1] for row in permutations(range(5)))
    print(f"w={previous} target={target} k={rank} hits={hits}/120 empirical={hits / 120:.3f}")
    assert hits == 96

if __name__ == "__main__":
    probe()
