"""Frozen-input audit with exact integer costs in 1/3600 passenger-minute units."""
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
import csv
import json
import math
import statistics
import sys

project = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
inputs = project/'evidence/frozen/inputs.csv'
rows = list(csv.DictReader(inputs.open()))
parts = defaultdict(list)
for r in rows:
    parts[r['split']].append((int(r['day']), r['quality'], int(r['eta']), int(r['transfers']),
                              int(r['onboard']), int(r['rate']), int(r['arrival'])))
assert len(set((r['split'], r['day'], r['index']) for r in rows)) == len(rows)
grid = tuple(range(0, 121, 15))
offsets = sorted(range(-60, 61, 15), key=lambda v: (abs(v), v))
def loss(arrival, cap, m, b, rate):
    d = min(cap, max(0, arrival))
    wait = (600-arrival) if arrival > cap else max(0, -arrival)
    return 60*(m*wait + b*d) + rate*d*d

@cache
def point(t, m, b, rate):
    return min(grid, key=lambda c: loss(t, c, m, b, rate))

hist = defaultdict(Counter)
for _, quality, eta, m, b, rate, t in parts['fit']:
    hist[quality][t-eta] += 1
    hist['pooled'][t-eta] += 1

@cache
def empirical(q, eta, m, b, rate):
    return min(grid, key=lambda c: sum(n*loss(eta+residual, c, m, b, rate)
                                        for residual, n in hist[q].items()))

def score(r, strategy, value):
    day, q, eta, m, b, rate, t = r
    if t <= 0 or m == 0:
        c = 0
    elif strategy == 'point':
        c = point(eta + value, m, b, rate)
    elif strategy == 'quality-adjusted':
        c = point(eta + value[q], m, b, rate)
    elif strategy == 'fixed':
        c = value
    else:
        c = empirical(q if strategy == 'distribution' else 'pooled', eta, m, b, rate)
    return loss(t, c, m, b, rate)

def tune(method, choices, train):
    return min(choices, key=lambda v: sum(score(r, method, v) for r in train))

tune_rows = parts['tune']
fixed = tune('fixed', grid, tune_rows)
adjusted = tune('point', offsets, tune_rows)
stratified = {q:tune('point', offsets, [r for r in tune_rows if r[1]==q]) for q in ('steady','variable')}
def compare(rules):
    out = {}
    for method, v in rules:
        ds = defaultdict(list)
        for r in parts['test']:
            ds[r[0]].append((score(r,'distribution',None)-score(r,method,v))/3600)
        delta = [statistics.mean(x) for x in ds.values()]
        mid = statistics.mean(delta)
        width = 2.039513446*statistics.stdev(delta)/math.sqrt(len(delta))
        out[method] = [mid, mid-width, mid+width]
    return out
print(json.dumps(dict(splits={k:len(v) for k,v in parts.items()}, fixed=fixed,
                      global_offset=adjusted, class_offsets=stratified, paired_distribution_minus=compare(
                          [('point',adjusted),('quality-adjusted',stratified),('pooled',None)])), indent=2))
