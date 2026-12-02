import csv, gzip, math, sys
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

data=Path(sys.argv[1])
key=lambda r: tuple(r[k] for k in ('length','beta_j','initial','kernel'))
with gzip.open(data/'curves.csv.gz','rt') as f:
    curves=defaultdict(list)
    for r in csv.DictReader(f): curves[key(r)].append(r)
energy_error=heatbath_error=0.
with (data/'summary.csv').open() as f: summary=list(csv.DictReader(f))
for r in summary:
    L,beta,init,k=key(r); L=int(L); b=float(beta); u=math.tanh(b)
    exact_e=-(u+u**(L-1))/(1+u**L)
    energy_error=max(energy_error,abs(exact_e-float(r['eq_energy'])))
    seq=curves[key(r)]
    for field,col in [('energy_bias','energy_t'),('magnetization_bias','magnetization_t'),('tv','tv_t')]:
        t=1+max((i for i,x in enumerate(seq) if float(x[field])>float(r['epsilon'])),default=-1)
        assert r[col]==(str(t) if t<len(seq) else '')
    if k=='heatbath':
        m0=float(seq[0]['magnetization'])
        decay=1-(1-math.tanh(2*b))/L
        for i,x in enumerate(seq):
            heatbath_error=max(heatbath_error,abs(m0*decay**i-float(x['magnetization'])))
print('rows,curves,energy_max_abs,heatbath_m_max_abs',len(summary),sum(map(len,curves.values())),energy_error,heatbath_error)
L=5; p=[F(0)]*(2**L-1)+[F(1)]; tv=[]
for i in range(61):
    tv.append(sum(abs(x-F(1,2**L)) for x in p)/2)
    p=[sum(p[s^(1<<j)] for j in range(L))/L for s in range(len(p))]
print('exact TV suffix',1+max(t for t,v in enumerate(tv) if v>F(1,2)), 'TV[0:5]',*[str(x) for x in tv[:5]], 'TV[60]',tv[-1])
