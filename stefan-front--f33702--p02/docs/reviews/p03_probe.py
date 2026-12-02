"""Reviewer-only direct temperature stencil and independent high-precision similarity solution."""
import math, sys
from pathlib import Path
import mpmath as mp
sys.path.insert(0,sys.argv[1])
from model import simulate, Similarity
err=0.
for ste in (.2,1.,3.,7.75):
    for w in (0.,.0125,.025,.37):
        for n in (17,32,63):
            t=.0113
            dx=1/n
            count=math.ceil(t/(.29*dx**2))
            dt=t/count
            H=[0.]*n
            for _ in range(count):
                T=[h-min(1.,max(0.,h/(w+1/ste)))/ste for h in H]
                pad=[2-T[0]]+T+[T[-1]]
                H=[h+dt/dx**2*(pad[i]+pad[i+2]-2*pad[i+1]) for i,h in enumerate(H)]
            row,T,f,obs=simulate(ste,w,n,1.,.29,[t])[0]
            err=max(err,max(abs(a-b) for a,b in zip(H,obs)))
print("48 independently stepped cases, largest cell-H deviation",err)
assert err<1e-13
mp.mp.dps=60
def bisect(fn,lo,hi):
    for _ in range(160):
        mid=(lo+hi)/2
        if fn(mid)>0:hi=mid
        else:lo=mid
    return (lo+hi)/2
delta=0.
for ste,w in [(0.01,1e-7),(0.02,.83),(.53,.037),(2.75,.013),(9.9,.949)]:
    W,S=mp.mpf(w),mp.mpf(ste)
    d=W/(W+1/S)
    # Log ratio of two interface fluxes, direct erfc and exp at 60 digits, no erfcx expansion.
    def mismatch(b):
        return mp.log(W/mp.sqrt(d)) - b*b/d-mp.log(mp.erfc(b/mp.sqrt(d))) - (mp.log(1-W)-b*b-mp.log(mp.erf(b)))
    b=bisect(mismatch,mp.mpf(0),mp.mpf(4))
    ratio=lambda x:mp.erfc(x/mp.sqrt(d))/mp.erfc(b/mp.sqrt(d))
    eta=bisect(lambda x:mp.mpf('.5')-ratio(x),b,b+4)
    t=mp.mpf('.021')
    numerical=Similarity.solve(ste,w)
    delta=max(delta,float(abs(numerical.b-b)),float(abs(numerical.fronts(float(t))[1]-2*mp.sqrt(t)*eta)))
print('5 independent 60-digit diffuse roots/half-fraction locations max error',delta)
assert delta<1e-12
