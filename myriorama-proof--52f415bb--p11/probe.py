"""V0 — compare nominal seams, permutations and independent knife displacements."""
from itertools import permutations, product
from fractions import Fraction as F
import json
edges = {"Island": (20,20), "Lantern": (20,20), "Bridge": (20,22), "Inlet": (22,20)}
good = lambda a,b: abs(edges[a][1]-edges[b][0]) <= F(1,2)
pairs = [(a,b) for a,b in permutations(edges,2) if not good(a,b)]
orders = [p for p in permutations(edges) if all(good(a,b) for a,b in zip(p,p[1:]))]
offsets = [F(i,20) for i in range(-10,11)]
# Nominal heights both 20; gradients +1/2 and -1/4. Independent cuts.
samples = [(abs((20+a/2)-(20-b/4)),a,b) for a,b in product(offsets,repeat=2)]
worst = max(samples)
assert len(pairs)==4 and len(orders)==8 and worst[0]==F(3,8)
print(json.dumps(dict(bad_pairs=pairs,passing_orders=orders,knife_samples=len(samples),
                      max_gap_mm=float(worst[0]),witness_mm=[float(n) for n in worst[1:]]),indent=2))
