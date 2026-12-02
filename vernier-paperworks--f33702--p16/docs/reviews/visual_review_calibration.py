"""Independently solve the bounded print-factor problem with HiGHS linear programming."""
from fractions import Fraction as F
from pathlib import Path
import random
import sys
from scipy.optimize import linprog

sys.path.insert(0,str(Path.cwd()))
from model import Kit
from calibration import measured_interval

r = random.Random(743252)
counts = {True:0,False:0}
for i in range(224):
    reverse = bool(i & 1)
    shared = bool(i & 2)
    n = r.randint(3,12)
    travel = r.randint(2,10)
    p = F(r.randint(2,7),2)
    obj = Kit("retrograde" if reverse else "direct",p,n,travel)
    fixed = F(r.randint(475,526),10)
    slide = F(r.randint(475,526),10)
    gauge_error = F(r.randrange(4),10)
    tol = p*F((2 + i%3) if i%4 < 2 else i%4,4)
    # Start with a true-position classroom scenario; also inject inconsistent pairs.
    a = fixed/50
    b = a if shared else slide/50
    x = travel*p*F(r.randrange(0,21),20)*a
    main = list(range(-n-1 if reverse else 0,travel+1 if reverse else travel+n))
    v = [j*p*F(-n-1 if reverse else n-1,n) for j in range(n+1)]
    obs = []
    for j in r.sample(range(n+1),3):
        m = min(main,key=lambda k:abs(x+b*v[j]-k*a*p))
        obs.append((j,m))
    if i%6==0:
        obs.append((obs[0][0],r.choice(main)))
    rows=[[1,-float(travel*p),0]]
    right=[0]
    for j,m in obs:
        row=[1,-float(m*p),float(v[j])]
        rows.extend([row,[-z for z in row]])
        right.extend([float(tol)]*2)
    lo,hi=map(float,((fixed-gauge_error)/50,(fixed+gauge_error)/50))
    bounds=[(0,None),(lo,hi),(None,None) if shared else tuple(map(float,((slide-gauge_error)/50,(slide+gauge_error)/50)))]
    kwargs=dict(A_ub=rows,b_ub=right,bounds=bounds)
    if shared: kwargs.update(A_eq=[[0,1,-1]],b_eq=[0])
    minima=linprog([1,0,0],method='highs',**kwargs)
    exact=measured_interval(obj,obs,tol,fixed,None if shared else slide,gauge_error)
    assert minima.success == bool(exact['interval_mm'])
    counts[minima.success]+=1
    if minima.success:
        maxima=linprog([-1,0,0],method='highs',**kwargs)
        assert maxima.success
        lo,hi=exact['interval_mm']
        assert abs(minima.fun-float(lo))<1e-6 and abs(maxima.fun+float(hi))<1e-6
        for record in exact['endpoint_witnesses']:
            d,fa,fb=[record[k] for k in ('physical_mm','main_factor','slider_factor')]
            assert all(abs(d+fb*v[j]-fa*m*p)<=tol for j,m in obs)
print("HiGHS projection:",counts[True],"nonempty intervals with verified endpoints;",counts[False],"infeasible.")
