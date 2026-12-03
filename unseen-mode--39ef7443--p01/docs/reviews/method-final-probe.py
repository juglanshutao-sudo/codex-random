"""Independent final method checks. Run from the project directory."""
import csv
import gzip
import math
import random
import sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from report import summarize
from study import Cell, grid, trial

c = grid()[46]
rows = [r for i in range(40) for r in trial(c, i, 20261202, 0)]
shuffled = list(rows)
random.Random(955).shuffle(shuffled)
assert summarize([c], rows, 0, 40) == summarize([c], shuffled, 0, 40)
for invalid in (rows[1:], rows + rows[:1]):
    try:
        summarize([c], invalid, 0, 40)
    except ValueError:
        continue
    raise AssertionError("invalid pairing accepted")
try:
    Cell(0, 'tiny', 1e-160, .35, .01, 32)
except ValueError:
    pass
else:
    raise AssertionError("tiny d accepted")

groups = defaultdict(list)
for source in ('study', 'weak-mode'):
    with gzip.open(f'results/{source}/trials.csv.gz', 'rt') as f:
        for r in csv.DictReader(f):
            if r['arm'] != 'direct':
                groups[source, r['cell'], r['arm']].append(r)
checked = 0
with gzip.open('results/threshold-audit/audit.csv.gz', 'rt') as f:
    for v in csv.DictReader(f):
        rows = groups[v['archive'], v['cell'], v['arm']]
        d,p,n = float(v['d']), float(v['p']), int(v['n'])
        q = .5*math.erfc(d/(2*math.sqrt(2)))
        truth = (1-p)*q+p*(1-q) if v['observable']=='region' else .5*(1+math.exp(-2*math.pi**2/d**2))
        kcut = min(.7,1-1/math.log10(n))
        silent = bad = passed = unknown = hit_bad = nohit_bad = 0
        for r in rows:
            failed = abs(float(r[f"{v['method']}_{v['observable']}"])-truth)>float(v['error_cut'])
            eligible = bool(r['k']) and math.isfinite(float(r['k']))
            ok = eligible and float(r['k'])<kcut and float(r['ess'])>=float(v['ess_cut'])
            silent += int(failed and ok)
            bad += failed
            passed += ok
            unknown += int(not eligible)
            if int(r['latent']):
                hit_bad += failed
            else:
                nohit_bad += failed
        for key,observed in [('silent_num',silent),('bad_num',bad),('pass_num',passed),
                             ('indeterminate_num',unknown),('bad_hit_num',hit_bad),('bad_nohit_num',nohit_bad)]:
            assert int(v[key]) == observed, (v['archive'],v['cell'],key)
        assert int(v['silent_den'])==len(rows)
        checked+=1
assert checked==58*12*24
print("40 reordered paired runs invariant; missing/duplicate rows and tiny gap rejected")
print("Independent analytic truths and threshold classifications checked",checked,"complete rows")
