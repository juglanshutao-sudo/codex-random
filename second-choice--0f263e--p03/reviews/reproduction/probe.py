"""Run in a frozen P03 extraction after generating 'run'."""
from collections import defaultdict
import csv
import json
import random
import statistics


with open('design.json') as f:
    design = json.load(f)
with open('run/replicates.csv') as f:
    records = list(csv.DictReader(f))
cells = defaultdict(dict)
for row in records:
    cells[row['regime'],int(row['rep'])][row['method']] = row
largest = 0
rates = defaultdict(list)
for reg in design['regimes']:
    name = reg['name']
    p, q, u, v = reg['prob']
    for rep in range(design['replicates']):
        rng = random.Random(f"{design['seed']}|{name}|{rep}|holdout")
        methods = cells[name,rep]
        stocks = {tuple(int(row[k]) for k in ('stock_A', 'stock_B')) for row in methods.values()}
        totals = {stock: [0,0,0,0,0] for stock in stocks}  # lost-A, lost-B, leftover-A/B, substitutes
        for _ in range(design['test_days']):
            orders = []
            for _ in range(design['shelf']['slots']):
                x, y = rng.random(), rng.random()
                if x < p:
                    orders.append((0,y<u))
                elif x < p+q:
                    orders.append((1,y<v))
            for stock in stocks:
                left = list(stock)
                t = totals[stock]
                for who, can_switch in orders:
                    other = 1-who
                    if left[who]:
                        left[who] -= 1
                    elif can_switch and left[other]:
                        left[other] -= 1
                        t[4] += 1
                    else:
                        t[who] += 1
                t[2] += left[0]
                t[3] += left[1]
        substitutions = {}
        for meth,row in methods.items():
            counts = totals[int(row['stock_A']),int(row['stock_B'])]
            daily = sum(a*b for a,b in zip(counts, design['shelf']['lost']+design['shelf']['leftover']))/design['test_days']
            largest = max(largest, abs(daily-float(row['cost'])))
            assert counts[4] == int(row['sold'])-int(row['first'])
            substitutions[meth] = counts[4]/design['test_days']
        if 'exposure' in methods:
            saving = float(methods['naive']['cost'])-float(methods['exposure']['cost'])
            extra = substitutions['exposure']-substitutions['naive']
            rates[name].append((saving, extra))
print(f'{len(records)} replayed plans, maximum cost disagreement {largest:.3g}')
assert largest < 1e-11
for name in ['A_to_B','B_to_A']:
    saving, extra = map(statistics.mean, zip(*rates[name]))
    print(f'{name}: saved={saving:.6f} excess substitutes/day={extra:.6f} '
          f'break-even cost={saving/extra:.6f} savings at fee 0.25={saving-0.25*extra:.6f}')
