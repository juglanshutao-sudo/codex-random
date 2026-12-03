"""Check study decisions from saved projections without importing Abel Rim."""
import csv
import gzip
import json
from collections import Counter, defaultdict
from math import sqrt
from pathlib import Path
import sys

import numpy as np


def decisions(x, k1, k2):
    peaks = [i for i in range(1, len(x)-1) if x[i-1] < x[i] > x[i+1]]
    left = [p for p in peaks if abs(k1-p) <= 1]
    right = [p for p in peaks if abs(k2-p) <= 1]
    possible = []
    for p in left:
        for q in right:
            if q-p >= 2 and min(x[p],x[q]) > 0:
                v = min(x[p+1:q])
                possible.append((v <= 0.8*min(x[p],x[q]), 1-v/min(x[p],x[q])))
    return len(set(left+right)), any(ok for ok,_ in possible), max((v for _,v in possible), default=None)


def operator(n, lam):
    r = np.arange(n+1)/n
    b = (np.arange(n)+.5)/n
    # Scalar full annular chord. Independent direct solve of normal equations.
    def outer(r,b):
        return 2*sqrt(max(0.,r*r-b*b))
    a = np.array([[outer(hi,t)-outer(lo,t) for lo,hi in zip(r,r[1:])] for t in b])
    if lam == 0:
        return np.linalg.solve(a, np.eye(n))
    d = np.eye(n)[:-1]-np.eye(n)[1:]
    alpha = lam*np.linalg.svd(a, compute_uv=False)[0]/np.linalg.svd(d, compute_uv=False)[0]
    return np.linalg.solve(a.T@a+alpha**2*d.T@d, a.T)


def verify(folder):
    with gzip.open(folder/'observations.csv.gz','rt') as f:
        measurements = defaultdict(list)
        for row in csv.DictReader(f):
            key = tuple(row[k] for k in ('cells','width','separation','noise','seed'))
            measurements[key].append(float(row['measured']))
    with gzip.open(folder/'diagnostics.csv.gz','rt') as f:
        checked = 0
        counts = defaultdict(Counter)
        shallow_seeds = {}
        operators = {}
        for row in csv.DictReader(f):
            n, sep, lam = int(row['cells']), int(row['separation']), float(row['lambda'])
            if (n,lam) not in operators:
                operators[n,lam] = operator(n,lam)
            key = tuple(row[k] for k in ('cells','width','separation','noise','seed'))
            x = operators[n,lam] @ measurements[key]
            left = n//2-sep//2
            peak_count, passed, drop = decisions(x,left,left+sep)
            assert passed == (row['reason']=='resolved')
            assert peak_count == int(row['window_peak_count'])
            if drop is not None:
                assert abs(drop-float(row['valley_drop_fraction'])) < 1e-10
            if (float(row['width']),sep,float(row['noise']),lam) == (.65,4,.01,1.):
                counts[n][row['reason']] += 1
                if n == 32 and drop is not None:
                    shallow_seeds[row['seed']] = drop
            checked += 1
    assert checked == 3600
    assert set(shallow_seeds) == {'1','2','3','12','18'}
    print(json.dumps(dict(double_shell_decisions_checked=checked, H2_strong=counts,
                          N32_shallow_valley_by_seed=shallow_seeds),indent=2))


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
