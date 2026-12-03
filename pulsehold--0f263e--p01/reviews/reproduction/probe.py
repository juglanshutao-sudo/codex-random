"""Run in a frozen P01 extraction after generating 'run'."""
from collections import Counter, defaultdict
import csv
from functools import cache
import json
from math import sqrt
from statistics import mean, stdev

from scipy.stats import t


def cost(arrival, cap, demand, aboard, rate):
    hold = max(0, min(arrival, cap))
    wait = max(-arrival, 0) if arrival <= cap else 600-arrival
    return 60*(demand*wait + aboard*hold) + rate*hold**2  # passenger-minutes times 3600


with open('run/inputs.csv') as f:
    data = list(csv.DictReader(f))
with open('run/fit.json') as f:
    model = json.load(f)
assert model['comparator'] == 'adjusted'
histogram = defaultdict(Counter)
for row in data:
    if row['split'] == 'fit':
        histogram[row['quality']][int(row['arrival']) - int(row['eta'])] += 1


@cache
def caps(quality, eta, demand, aboard, rate):
    def expected(a):
        return sum(n*cost(eta+noise, a, demand, aboard, rate) for noise,n in histogram[quality].items())
    grid = model['grid_s']
    return (min(grid, key=expected),
            min(grid, key=lambda a: cost(eta+model['offset_s'], a, demand, aboard, rate)))


changes = {}
for shift in range(61):
    days = defaultdict(list)
    for row in data:
        if row['split'] != 'test':
            continue
        eta, demand, aboard, rate, arrival = map(int,(row[k] for k in ('eta','transfers','onboard','rate','arrival')))
        actual = arrival+shift
        control, baseline = caps(row['quality'], eta, demand, aboard, rate) if actual > 0 and demand else (0,0)
        days[int(row['day'])].append((cost(actual, control, demand, aboard, rate) -
                                     cost(actual, baseline, demand, aboard, rate))/3600)
    daily = [mean(r) for r in days.values()]
    avg = mean(daily)
    radius = t.ppf(0.975, len(daily)-1) * stdev(daily) / sqrt(len(daily))
    changes[shift] = avg, avg-radius, avg+radius
for shift in [0, 1, 14, 15, 16, 30, 60]:
    print(f'{shift:2d}s', *(f'{x:+.6f}' for x in changes[shift]))
print('positive mean shifts:', [s for s,v in changes.items() if v[0] > 0])
with open('run/summary.csv') as f:
    rows = {r['scenario']: r for r in csv.DictReader(f) if r['rule'] == 'distribution'}
for shift, name in [(0, 'calibrated'), (60, 'late_shift')]:
    assert all(abs(x-float(rows[name][key]))<1e-8 for x, key in zip(changes[shift], ('delta','low','high')))
