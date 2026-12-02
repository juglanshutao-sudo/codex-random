from pathlib import Path
import csv, collections, sys
import numpy as np
from scipy.stats import binomtest
root=Path.cwd()
sys.path.insert(0,str(next(root.glob('pulse*'))))
from pulse import spectra, GRID, diagnose, METHODS
rows=list(csv.DictReader((next(root.glob('pulse-*'))/'data/trials.csv').open()))
q=[r for r in rows if (r['jitter'],r['sigma'],r['bias'])==('0.03','0.9','5.0')]
by=collections.defaultdict(dict)
for r in q: by[r['seed']][r['method']]=r['class']=='recovered'
b=sum(v['floating_ls'] and not v['centered_fourier'] for v in by.values())
c=sum(v['centered_fourier'] and not v['floating_ls'] for v in by.values())
print('discordant +/- and exact two-sided McNemar p:',b,c,binomtest(b,b+c).pvalue)
obs=collections.defaultdict(list)
for r in csv.DictReader((next(root.glob('pulse-*'))/'data/observations.csv').open()):
    if int(r['seed']) in (1002,1019): obs[tuple(r[k] for k in ('seed','jitter','sigma','bias'))].append((float(r['time_days']),float(r['value'])))
max_error=dict.fromkeys(METHODS,0)
for group in obs.values():
    t,y=np.array(group).T
    p=spectra(t,y)
    for i, f in enumerate(GRID):
        theta=2*np.pi*f*(t-t.min())
        d=np.column_stack((np.ones_like(t),np.cos(theta),np.sin(theta)))
        y0=y-y.mean()
        model=d@np.linalg.lstsq(d,y,rcond=1e-11)[0]
        estimates=(abs(np.exp(1j*theta)@y)**2/(len(y)*(y@y)),
                   abs(np.exp(1j*theta)@y0)**2/(len(y)*(y0@y0)),1-((y-model)@(y-model))/(y0@y0))
        for m,v in zip(METHODS,estimates): max_error[m]=max(max_error[m],abs(v-p[m][i]))
print('series',len(obs),'entries',len(obs)*len(GRID)*3,'max abs differences',max_error)
# Detect loss of scale invariance for fully representable observation values.
for scale in (1.,1e308):
    t=np.array([0.,0.4,1.3,1.8,2.6,3.9])
    y=np.array([1.,-1.,0.5,-0.25,0.125,0.3])*scale
    try:
        s=diagnose(t,y); print('scale',scale,{m:s[m]['peak'] for m in METHODS})
    except Exception as exc: print('scale',scale,type(exc).__name__,str(exc))
