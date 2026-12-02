"""Hand-counted mechanism probe, replay with python3 -B v0.py."""
from core import crossings, estimates

for name, rows, expected in (
    ("single pixel", [1], (2, 2, 2, 2)),
    ("3 by 2 solid", [7, 7], (4, 6, 8, 8)),
    ("two separated pixels", [5], (4, 4, 4, 4)),
    ("up-right pair", [1, 2], (4, 4, 2, 4)),
):
    counts = crossings(rows)
    if counts != expected:
        raise RuntimeError((name, counts, expected))
    print(f"{name:21s} H V D+ D- = {counts}   P4 = {estimates(counts, 1)['crofton4']:.8f}")
