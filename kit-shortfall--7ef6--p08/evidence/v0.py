"""Frozen V0 micro-experiment. Run from project root."""
from itertools import product
allowed = [('X','Y'), ('X',)]
for kits in (1,2):
    options = [a for a in allowed for _ in range(kits)]
    feasible = [p for p in product(*options) if all(p.count(s)<=1 for s in ('X','Y'))]
    print(f'kits={kits} feasible={feasible} demand={2*kits} neighbor_stock=2')
stock = {'X':1, 'Y':1}
greedy = []
for choices in allowed:
    for sku in choices:
        if stock[sku]:
            greedy.append(sku)
            stock[sku] -= 1
            break
print(f'first_fit={greedy} complete={len(greedy)==2}')
