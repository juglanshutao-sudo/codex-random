"""Brute geometry of a moving lattice with one-sided limits at both interval ends."""
import json,math,sys,random
from fractions import Fraction as F
from statistics import NormalDist
from pathlib import Path
from scipy.special import ndtr
sys.path.insert(0,str(Path.cwd()))
from phase_envelope import bounds
z=F(NormalDist().inv_cdf(.975))
def extrema(value,method):
    h=F(value); R=z+(h/2 if method=='expanded' else 0)
    # A change in admitted bins occurs whenever a center reaches either boundary.
    # Enumerate such events and interval centers rather than using the product's formula.
    cut=sorted({F(0),F(1),(-R/h)%1,(R/h)%1,F(1,2)})
    def integral(anchor,k1,k2):
        if k1>k2: return 0.
        return ndtr(float((k2-anchor+F(1,2))*h))-ndtr(float((k1-anchor-F(1,2))*h))
    def block(p): return math.ceil(p-R/h),math.floor(p+R/h)
    vals=[integral(p,*block(p)) for p in cut]
    zero_length=F(0)
    for l,r in zip(cut,cut[1:]):
        m=(l+r)/2; k1,k2=block(m)
        vals.extend(integral(t,k1,k2) for t in (l,m,r))
        # Integrand masses are stationary exactly when the accepted block is centered.
        center=F(k1+k2,2)
        if l<center<r: vals.append(integral(center,k1,k2))
        if k1>k2: zero_length+=r-l
    return min(vals),max(vals),float(zero_length)
rng=random.Random(3092)
crit=float(2*z)
steps=[row['step_over_sigma'] for row in json.load(open('evidence/phase_bounds.json'))[::2]]
steps+=([crit,math.nextafter(crit,0),math.nextafter(crit,math.inf),1e-8,130]+
        [10**rng.uniform(-2,1.5) for _ in range(120)])
mx=0
for h in steps:
    for m in ('inverse','expanded'):
        lo,hi,zlen=extrema(h,m); out=bounds(h,m)
        err=max(abs(out['coverage_infimum']-lo),abs(out['coverage_maximum']-hi),abs(out['zero_coverage_phase_fraction']-zlen))
        mx=max(err,mx);assert err<5e-15,(h,m,err)
        if m=='inverse' and h in (math.nextafter(crit,0),crit,math.nextafter(crit,math.inf),2,4):
            print(h,lo,hi,zlen)
print("phase envelopes",2*len(steps),"max independent extremum discrepancy",float(mx))
