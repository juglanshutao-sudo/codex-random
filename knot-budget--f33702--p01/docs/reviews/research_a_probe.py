"""Audit every preregistered condition using integer chord residuals. Takes study data directory."""
from pathlib import Path
from collections import defaultdict
import csv
import sys

p = Path(sys.argv[1])
traces = defaultdict(list)
for r in csv.DictReader((p/'samples.csv').open()):
    traces[r['family'], r['seed']].append((int(r['time']), int(r['value'])))

def feasible(points, i, j, epsilon):
    t, y = points[i]; dt = points[j][0]-t; dy = points[j][1]-y
    return all(abs((yy-y)*dt-dy*(tt-t)) <= epsilon*dt for tt,yy in points[i+1:j])

def score(points, epsilon):
    n = len(points)
    best = [0] + [n]*(n-1)
    for j in range(1,n):
        best[j] = 1+min(best[i] for i in range(j) if feasible(points,i,j,epsilon))
    left = count = 0
    while left < n-1:
        right = left+1
        while right+1 < n and feasible(points,left,right+1,epsilon):
            right += 1
        assert feasible(points,left,right,epsilon)
        left = right; count += 1
    return best[-1], count

n = h2 = increased = decreased = tied = 0
for r in csv.DictReader((p/'conditions.csv').open()):
    xy = traces[r['family'], r['seed']]; eps = int(r['epsilon'])
    opt, greedy = score(xy,eps); regular,_ = score(list(enumerate(y for t,y in xy)),eps)
    assert (opt,greedy,regular) == tuple(int(r[k]) for k in ('optimal_segments','greedy_segments','regular_segments'))
    h2 += 10*greedy > 11*opt; increased += regular > opt; decreased += regular < opt; tied += regular == opt; n+=1
print('traces',len(traces),'conditions',n,'H2 exceptions',h2,'regular + - =',increased,decreased,tied)
