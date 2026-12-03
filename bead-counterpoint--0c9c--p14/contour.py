"""Rank single row-cycle edits by the sum of melodic distances in semitones."""
from itertools import combinations

from cycles import cycles, switch


def motion(row, palette, loop):
    pitches = [palette[s] for s in row]
    neighbors = pitches[1:] + (pitches[:1] if loop else [])
    return sum(abs(a - b) for a, b in zip(pitches, neighbors))


def ranked(grid, palette, pair=None, loop=False, angular=False):
    costs = [motion(row, palette, loop) for row in grid]
    start = sum(costs)
    choices = []
    pairs = [pair] if pair else combinations(range(1, len(grid) + 1), 2)
    for a, b in pairs:
        for orbit in cycles(grid, a, b):
            if len(orbit) == len(grid):
                continue
            proposed, beats = switch(grid, a, b, orbit[0])
            delta = sum(motion(proposed[r-1], palette, loop) - costs[r-1] for r in (a, b))
            choices.append((delta, a, b, orbit[0], beats))
    choices.sort(key=lambda t: (-t[0] if angular else t[0], t[1], t[2], t[4][0]))
    return start, choices
