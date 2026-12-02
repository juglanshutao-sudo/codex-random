"""Run from repository root against a checked-out batch. All inputs generated here."""
from pathlib import Path
import itertools, math, sys
from fractions import Fraction as Q
from statistics import NormalDist
import numpy as np
for i in range(1,5):
 sys.path.insert(0,str(next(Path.cwd().glob(f'*--d87c50--p{i:02}'))))
from ratio import fieller
from forward import Model, forward, decimal_log
from circles import fit_circles
from clocks import curve
rng=np.random.default_rng(11611)
n=0
for corr in [-.999,-.9,0,.93,.999]:
 for sx,sy in [(9,.015),(.3,11)]:
  for x,y in rng.normal(size=(40,2)):
   k=1.55
   s=fieller(x,y,sx=sx,sy=sy,corr=corr,z=k)
   for z in [-100,-4,-.31,0,.004,.6,2,23,1000]:
    truth=(y-z*x)**2<= k*k*(sy*sy-2*z*corr*sx*sy+(z*sx)**2)
    assert bool(s.contains(z))==truth
    n+=1
print('P01: score inequality agrees on',n,'off-grid probes')
# Exploit automatic rounding to unity only as a numerical counterexample in our own model.
m=Model([1],[[1]],[[10**20,1]])
seq=[0]*300
print('P02: rare complementary symbol / nearly unit mass; exact prediction',300*math.log1p(-1/(10**20+1)), 'decimal',decimal_log(m,seq),'log',forward(m,seq,'log').logp)
for phi in [-1.35,.27,2.9]:
 t=np.linspace(phi,phi+.77,71)
 pts=13.75*np.array([np.cos(t),np.sin(t)]).T+[23.,-7.5]
 for o in [0,1e6]:
  fits=fit_circles(pts+o)
  assert all(f.status=='ok' and abs(f.radius-13.75)<2e-8 for f in fits)
print('P03: six translated/rotated arc fixtures x two methods return true radius 13.75')
total=0
for statuses in itertools.product(range(3),repeat=5):
 obs=list(zip([0,1,1,3,5],statuses)); fit=curve(obs)
 for t in [0,.5,1,2,3,5]:
  risk=5; cumulative=[Q(0),Q(0)];surv=Q(1);net=Q(1)
  for k in sorted({a for a,_ in obs if a<=t}):
   now=[b for a,b in obs if a==k];d1,d2=now.count(1),now.count(2)
   cumulative[0]+=surv*Q(d1,risk);cumulative[1]+=surv*Q(d2,risk)
   surv*=Q(risk-d1-d2,risk);net*=Q(risk-d1,risk);risk-=len(now)
  got=fit.at(t)
  assert got.risk==sum(a>=t for a,_ in obs)
  assert max(abs(float(a)-b) for a,b in zip([*cumulative,surv,1-net],got[1:]))<1e-13
  total+=1
print('P04:',total,'five-unit event/censor/tied horizon rows agree with exact fraction products and risk counts')
