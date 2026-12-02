"""Exhaustive independent occupancy oracle on an eight-sector circle."""
import itertools
import json
import sys
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase_math import fold, largest_arcs, next_window

anchor = F(2450000)
period = F(4, 5)
cases = []
for n in range(1, 9):
    for samples in itertools.combinations(range(8), n):
        # Oracle walks one sector at a time until it hits a sampled boundary.
        walk = {}
        for start in samples:
            for distance in range(1, 9):
                if (start + distance) % 8 in samples:
                    walk[start] = distance
                    break
        expected = sorted(k for k, v in walk.items() if v == max(walk.values()))
        arcs = largest_arcs([F(k, 8) for k in samples])
        assert [a.start * 8 for a in arcs] == expected
        assert all(a.width == F(max(walk.values()),8) for a in arcs)
        for a in arcs:
            for step in range(-16,17):
                after = anchor + step * period/8
                start, remaining, end = next_window(a, anchor, period, after)
                assert end > after >= end - period
                assert remaining == max(start, after) and remaining < end
                assert fold(start, anchor, period)[1] == a.start
                assert fold(end, anchor, period)[1] == a.end
        cases.append(dict(occupied=samples, widest_steps=max(walk.values()), starts=expected))
assert fold(anchor-F(1,5), anchor, period) == (-1,F(3,4))
assert fold(anchor - period, anchor, period) == (-1,0)
print(json.dumps(dict(grid_sectors=8,oracle="clockwise single-sector walk",case_count=len(cases),cases=cases), separators=(",",":")))
