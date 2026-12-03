"""Fixed V0 experiment (separate from production code)."""
import csv
import json
from collections import defaultdict
from math import log
from pathlib import Path
from statistics import median, correlation

ROOT = Path(__file__).resolve().parents[1]
target = 'CORT-S-190'
result = {}
for name in ['measured', 'injected']:
    widths = defaultdict(dict)
    with (ROOT / 'data' / (name+'.csv')).open() as f:
        for row in csv.DictReader(f):
            widths[row['core']][int(row['year'])] = float(row['width'])
    signal = {k: {y: log(w)-log(v[y-1]) for y,w in v.items()
                  if y-1 in v and min(w,v[y-1])>0} for k,v in widths.items()}
    peers = {y: median([v[y] for k,v in signal.items() if k!=target and y in v])
             for y in range(1928,1962)}
    years = list(range(1930,1960))
    result[name] = {s: round(correlation([signal[target][y] for y in years],
                                        [peers[y+s] for y in years]), 6)
                    for s in range(-2,3)}
print(json.dumps(result, indent=2))
