"""V0: sample a bed by effort mass, then place the fossil uniformly in it."""
import json
import random

rng = random.Random(903)
n, repeats, end, split, tail = 8, 2000, 80, 40, 0.12
mass = split + tail * (end - split)
q = 0.05 ** (1 / n)
hits = [0, 0]
for _ in range(repeats):
    fossils = [rng.uniform(0, split) if rng.random() < split / mass
               else rng.uniform(split, end) for _ in range(n)]
    highest = max(fossils)
    observed_mass = min(highest, split) + tail * max(0, highest - split)
    hits[0] += highest >= end * q
    hits[1] += observed_mass >= mass * q
print(json.dumps(dict(seed=903, n=n, repeats=repeats, metre_hits=hits[0],
                      effort_hits=hits[1], coverage=[h / repeats for h in hits])))
