"""Rebuild transfer from published parameters without importing learner/simulator."""
import csv
import math
import statistics as st
import sys

rates = ((.8,.75),(1,1.2),(1.2,.85),(1.35,1.4),(1.55,1.1),(1.7,1.55),(1.95,1.05),(2.1,1.7))
def expected(fit, future):
    terms = []
    for h,a in rates:
        for p,c in zip((1,a,h,h*a),(-h*a,h,a,-1)):
            terms.append(math.exp(-h-a)*p*(1+c*future)*math.log1p(c*fit))
    return math.fsum(terms)/len(rates)

rows = list(csv.DictReader(open(sys.argv[1])))
lo = -1/max(h for h,a in rates)
hi = 1/max(h*a for h,a in rates)
for size in (80,320,960,2400):
    fs = [float(row['fitted_rho']) for row in rows if int(row['train']) == size]
    for eps in (1e-14,1e-10,1e-6,.001):
        fits = [lo+eps if abs(f-lo)<1e-8 else hi-eps if abs(f-hi)<1e-8 else f for f in fs]
        at0 = st.mean(expected(f,0) for f in fits)
        stable = st.mean(expected(f,-.16) for f in fits)
        root = .16*at0/(stable-at0)
        print(f'n={size} epsilon={eps:g} stable_gain={stable:+.8f} crossing={root:+.8f}')

from pathlib import Path
reps = list(csv.DictReader((Path(sys.argv[1]).parent/'replicates.csv').open()))
for regime in ('stable','null','reversal'):
    v = [float(row['baseline_nll'])-float(row['fitted_nll']) for row in reps if row['regime']==regime]
    mid = st.mean(v)
    delta = 2.0226909200367604*st.stdev(v)/math.sqrt(len(v))
    print(f'{regime} independently paired NLL gain {mid:+.9f} interval [{mid-delta:+.9f},{mid+delta:+.9f}]')
