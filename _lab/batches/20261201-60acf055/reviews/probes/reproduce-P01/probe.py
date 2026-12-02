import csv, gzip, math, pathlib, sys
from fractions import Fraction as F
d=pathlib.Path(sys.argv[1])
with gzip.open(d/'curves.csv.gz','rt') as f: raw=list(csv.DictReader(f))
errors=[]
for r in raw:
    n=int(r['length']); b=float(r['beta_j']); t=int(r['step'])
    if r['kernel']=='heatbath':
        m0=1 if r['initial']=='plus' else 0
        errors.append(abs(float(r['magnetization'])-m0*(1-(1-math.tanh(2*b))/n)**t))
with (d/'summary.csv').open() as f: summaries=list(csv.DictReader(f))
assert max(errors)<1e-12
errors_e=[]
for r in summaries:
    n=int(r['length']); u=math.tanh(float(r['beta_j']))
    errors_e.append(abs(float(r['eq_energy'])+(u+u**(n-1))/(1+u**n)))
assert max(errors_e)<1e-12
print('heatbath records',len(errors),'max error',max(errors),'E comparisons',len(errors_e),'max error',max(errors_e))
counts=[0]*31+[1]; tvs=[]
for t in range(31):
    tvs.append(sum(abs(F(c,5**t)-F(1,32)) for c in counts)/2)
    counts=[sum(counts[s^(1<<j)] for j in range(5)) for s in range(32)]
print('L5,beta=0, exact last-outside + 1:',1+max(t for t,v in enumerate(tvs) if v>F(1,2)),'final',tvs[-1])
