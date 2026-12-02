"""Small independently inspectable core experiment."""
from math import hypot
from metric import MASKS, transform

sources = [(1, 4), (9, 1)]
for name, mask in MASKS.items():
    values, edges = transform(12, 7, sources, mask)
    mismatches = 0
    worst = 0
    for y in range(7):
        for x in range(12):
            ticks = min(mask.ticks(x-a, y-b) for a, b in sources)
            mismatches += ticks != values[12*y+x]
            euclidean = min(hypot(x-a, y-b) for a, b in sources)
            if euclidean:
                worst = max(worst, abs(values[12*y+x]/mask.axis/euclidean-1))
    print(f"{name:6} pixels=84 path_mismatch={mismatches} edges={edges} max_abs_rel={worst:.6f}")
    assert mismatches == 0
