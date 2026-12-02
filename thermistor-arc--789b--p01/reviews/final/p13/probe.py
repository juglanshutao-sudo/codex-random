"""Portable replay of the /root/p13 final-review probe. Run from the project root."""
import os
if not __debug__:
    raise SystemExit("Run Python with assertions enabled.")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
import csv,itertools,math
import numpy as np
from pathlib import Path
root=Path.cwd()
table={}
for row in csv.DictReader((root/'data/omega44006.csv').open()):
    s=row['printed_resistance']; unit=1000 if s.endswith('K') else 1; s=s.rstrip('K')
    decimals=len(s.split('.')[1]) if '.' in s else 0
    table[int(row['temp_c'])]=(float(s)*unit,unit*10**(-decimals)/2)
out={(r['layout'],r['model'],int(r['temp_c'])):r for r in csv.DictReader((root/'evidence/v3/printing.csv').open())}
layouts=[(-20,40,100),(0,40,80),(30,40,50)]
T=np.array(sorted(table.keys()-set(t for la in layouts for t in la)))
assert len(T)==114 and len(out)==684
delta=0
for l,m in itertools.product(layouts,('sh3','beta_lsq3')):
    key='/'.join(map(str,l)); y=1/(np.array(l)+273.15)
    def predict(signs):
        x=np.log([table[t][0]+s*table[t][1] for t,s in zip(l,signs)])
        evalx=np.log([table[t][0]+signs[-1]*table[t][1] for t in T])
        if m=='sh3':
            coef=np.linalg.solve(np.array([x*0+1,x,x**3]).T,y)
            return 1/(coef[0]+coef[1]*evalx+coef[2]*evalx**3)-273.15-T
        coef=np.polynomial.polynomial.polyfit(x,y,1)
        return 1/(coef[0]+coef[1]*evalx)-273.15-T
    nominal=predict((0,0,0,0)); vals=np.array([predict(s) for s in itertools.product((-1,1),repeat=4)])
    for col,arr in [('nominal_error',nominal),('corner_min',vals.min(0)),('corner_max',vals.max(0))]:
        delta=max(delta,max(abs(v-float(out[key,m,int(t)][col])) for v,t in zip(arr,T)))
    print(key,m,np.max(abs(nominal)),np.max(abs(vals)))
print('rows', len(out),'max delta',delta)
assert delta<1e-9
