import csv, sys
from collections import Counter
from pathlib import Path
import numpy as np
from pulse import diagnose, window_power

out=Path(sys.argv[1])
rows=list(csv.DictReader((out/'trials.csv').open()))
counts=list(csv.DictReader((out/'counts.csv').open()))
for cell in counts:
    picked=[r for r in rows if all(r[k]==cell[k] for k in ('jitter','sigma','bias','method'))]
    assert len(picked)==24
    audit=Counter(r['class'] for r in picked)
    assert all(int(cell[k])==audit[k] for k in ('recovered','daily_alias','other','ambiguous'))
t=np.arange(20,dtype=float)
t+=np.where(np.arange(20)%2==0,.25,-.25)
y=5+np.sin(2*np.pi*.72*t+.31)
r=diagnose(t,y)['floating_ls']
print('raw trial classifications agree with all 36 summary cells')
print('alternating time offsets',r['tied_peaks'],r['status'],r['peak_power'],'window powers f=1,f=2',window_power(t),window_power(t,2))
assert r['status']=='ambiguous' and r['tied_peaks']==[.72,1.28]
assert window_power(t)<1e-20 and window_power(t,2)>.99999999
