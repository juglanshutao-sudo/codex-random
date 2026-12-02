"""Independent vector finite-volume / Brent sharp-front oracle. Supply project root."""
from collections import defaultdict, Counter
import csv
import math
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import brentq

p = Path(sys.argv[1]); data = p/'data'

def trace(n, ste, w, times, fo=.25, length=1.):
    dx = length/n; h = np.zeros(n); x = (np.arange(n)+.5)*dx
    old = 0.; result=[]
    for endpoint in times:
        dt = endpoint-old; steps = math.ceil(dt/(fo*dx*dx))
        factor=(dt/steps)/dx**2
        for _ in range(steps):
            liquid = np.clip(h/(1/ste+w),0.,1.)
            temperature = h - liquid/ste
            # Reflect the Dirichlet hot wall and duplicate the insulated exterior centre.
            temp_boundary=np.concatenate(([2.-temperature[0]],temperature,[temperature[-1]]))
            h += factor * np.diff(temp_boundary,2)
        f=np.clip(h/(1/ste+w),0.,1.)
        front=np.interp(.5, np.r_[f[::-1],1.], np.r_[x[::-1],0.])
        result.append((front, dx*sum(f)))
        old=endpoint
    return result

def root(ste):
    return brentq(lambda z: math.sqrt(math.pi)*z*math.exp(z*z)*math.erf(z)-ste,0.,4.,xtol=1e-15)

rows=list(csv.DictReader((data/'sweep.csv').open())); groups=defaultdict(list)
for r in rows: groups[int(r['cells']),float(r['ste']),float(r['width'])].append(r)
calc={}; maxdiff=0.
for (n,ste,w), group in groups.items():
    times=[float(r['time']) for r in group]; sharp=root(ste)
    for r,t,(half,volume) in zip(group,times,trace(n,ste,w,times)):
        exact=2*sharp*math.sqrt(t)
        maxdiff=max(maxdiff,*[abs(v-float(r[k])) for v,k in [(half,'half'),(volume,'volume'),(exact,'sharp_front')]])
        calc[n,ste,w,t] = abs(half-exact),abs(volume-exact)
assert maxdiff<5e-12
worse=Counter(); count=0
for (n,ste,w,t),cur in calc.items():
    if w>0 and (n,ste,w/2,t) in calc:
        smaller=calc[n,ste,w/2,t]; count+=1
        for i in (0,1): worse[i]+=smaller[i]-cur[i]>1e-10
print('sweep rows',len(rows),'max absolute numerical disagreement',maxdiff,'comparison pairs',count,'worse',dict(worse))
assert (count,worse[0],worse[1])==(108,15,16)
phase_rows=list(csv.DictReader((data/'grid-phase.csv').open())); phase_count=Counter(); max_phase=0.
for r in phase_rows:
    n=int(r['cells']); target=(5.+int(r['sample'])/64)/32; t=(target/(2*root(3)))**2
    wide=trace(n,3.,.025,[t])[0][0]; narrow=trace(n,3.,.0125,[t])[0][0]
    change=abs(narrow-target)-abs(wide-target); phase_count[n]+=change>1e-10
    max_phase=max(max_phase,abs(change-float(r['abs_error_change'])))
assert phase_count=={32:33,64:7,128:0} and max_phase<5e-12
print('phase positions',len(phase_rows),'counts',dict(phase_count),'max discrepancy',max_phase)
for fo in (.25,.125):
    for length in (1.,2.):
        n=round(32*length); exact=2*root(3.)*.1
        errs=[abs(trace(n,3.,w,[.01],fo,length)[0][0]-exact) for w in (.025,.0125)]
        assert errs[1]-errs[0]>.001
        print('cell width 1/32 Fourier/domain/errors',fo,length,errs)
