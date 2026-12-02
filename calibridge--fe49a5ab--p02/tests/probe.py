"""Small feasibility check: enumerate every contiguous partition on 4 score levels."""
from itertools import combinations

totals = (2, 4, 2, 2)
hits = (0, 3, 0, 2)
ranked = []
for cuts in range(4):
    for split in combinations((1, 2, 3), cuts):
        edges = (0,) + split + (4,)
        values = []
        for a, b in zip(edges, edges[1:]):
            values.extend([sum(hits[a:b]) / sum(totals[a:b])] * (b - a))
        if values != sorted(values):
            continue
        loss = sum(h*(1-p)**2+(n-h)*p*p for n,h,p in zip(totals,hits,values))
        ranked.append((loss,tuple(values)))
best = min(ranked)
assert best == (1.5,(0.0,0.5,0.5,1.0))
print("optimal monotone fitted values", best[1], "total in-sample Brier loss",best[0])
scores = [(i + 0.5) / 41 for i in range(41)]
delta = sum((s - (.2 + .6*s))**2 for s in scores)/41
print("stable identity population Brier regret", format(delta,'.12f'))
assert .01332 < delta < .01333
