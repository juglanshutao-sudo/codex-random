# Standalone replay: import the implementation adjacent to this archived review.
from pathlib import Path
import sys
PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from allan import oadev, estimates
import numpy as np
import math
from experiment import simulate
for n in (17,1025,8193):
    y=np.tile([0.,1e-18], n//2)
    values=np.r_[1e-5,np.nan,y]
    print(n,oadev(values,1),1e-18/math.sqrt(2))
N=64
rng=np.random.default_rng(1234)
errs=[]
for rep in range(100):
    y=rng.normal(5e-9,1e-11,N)
    y[rng.integers(0,N,10)]=np.nan
    for m in (1,3,9):
        r=estimates(y,m)
        id=np.flatnonzero(np.isfinite(y))
        hold=[y[max(id[id<=j])] for j in range(id[0],N)]
        for method,series in [('contiguous',y),('hold',hold),('compress',y[id])]:
            ds=[]
            for i in range(len(series)-2*m+1):
                a,b=series[i:i+m],series[i+m:i+2*m]
                if all(math.isfinite(v) for v in [*a,*b]):
                    ds.append((math.fsum(b)-math.fsum(a))/m)
            n=len(ds)
            assert r[method][1]==n
            if n:
                ref=math.sqrt(math.fsum(v*v for v in ds)/(2*n))
                errs.append(abs(r[method][0]/ref-1))
print('900 independent method/mask cases max relative error:',max(errs))
panel=[(name,loss,int(mask.sum()),bool(mask[:16].any())) for name,loss,_,mask in simulate(8,3302082)]
print(panel)
