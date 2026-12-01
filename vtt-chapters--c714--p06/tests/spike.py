"""Standalone feasibility check. Run with PYTHONPATH=."""
from fractions import Fraction as F
from timeline import Track, anchor_positions, clips

tracks = [Track(3, 2), Track(2, 3), Track(6, 4)]
starts = [F(0), F(1), F(13, 6), F(19, 6)]
rows = list(clips(tracks, anchor_positions(tracks, starts)))
print("chapter, track, begin frame, exclusive end frame")
for row in rows:
    print(*row)
assert rows == [(0, 0, 0, 2), (1, 0, 2, 3), (1, 1, 0, 2),
                (2, 2, 0, 4), (3, 2, 4, 6)]
print("covered frames:", [sum(b-a for _, i, a, b in rows if i == j) for j in range(3)])
print("elapsed seconds:", sum(F(b-a, tracks[i].rate) for _, i, a, b in rows))
