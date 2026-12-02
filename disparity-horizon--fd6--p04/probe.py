"""V0: independent scalar membership probe on rounded measurements near zero."""
import math
import random
from statistics import NormalDist

z = NormalDist().inv_cdf(.975)
r = 2.0
h = 4.0
N = 30000
rng = random.Random(4100)
for phase in (0, .5):
    origin = r - phase * h
    hits = 0
    expanded_hits = 0
    shapes = dict(empty=0, unbounded=0, bounded=0)
    for _ in range(N):
        latent = r + rng.gauss(0, 1)
        observed = origin + h * math.floor((latent - origin) / h + .5)
        lo, hi = observed - z, observed + z
        shape = 'empty' if hi <= 0 else 'unbounded' if lo <= 0 else 'bounded'
        shapes[shape] += 1
        hits += lo <= r <= hi
        expanded_hits += lo - h/2 <= r <= hi + h/2
    print(f"phase={phase:g} draws={N} hit={hits} expanded_hit={expanded_hits} shapes={shapes}")
