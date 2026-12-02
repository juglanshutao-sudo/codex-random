from pathlib import Path
import sys, math
import numpy as np
root=Path.cwd()
sys.path.insert(0,str(next(root.glob('stencil*'))))
from transport import Case, solve, exact
def reference(case,time):
    n=case.cells; shift=((case.phase % n)/n + (case.speed*time)%1.)%1.
    def F(x):
        if case.shape=='hat':
            return (math.floor(x)*.25 + max(0.,min((x%1.)-.25,.25)))
        return .5*x + .45*math.sin(2*math.pi*x)/(2*math.pi)
    return np.array([n*(F((i+1)/n-shift)-F(i/n-shift)) for i in range(n)])
def scalar_step(arr,c,method):
    u=list(arr if c>0 else arr[::-1]); a=abs(c); n=len(u)
    flux=[]
    for i in range(n):
        d1=u[i]-u[(i-1)%n]; d2=u[(i+1)%n]-u[i]
        slope=0 if d1*d2<=0 or method=='upwind' else math.copysign(min(abs(d1),abs(d2)),d1)
        flux.append(a*u[i]+.5*a*(1-a)*slope)
    q=np.array([u[i]+flux[(i-1)%n]-flux[i] for i in range(n)])
    return q if c>0 else q[::-1]
mx_prof=mx_ref=0; ct=0
for n in (9,17,37):
 for shape in ('hat','sine'):
  for speed in (-1.73,.91):
   for method in ('upwind','minmod'):
    case=Case(shape,n,.63,speed,-2.31,.397); q,m=solve(case,method)
    oracle=reference(case,0.)
    c=case.speed*case.time*n/m['steps']
    for k in range(m['steps']): oracle=scalar_step(oracle,c,method)
    mx_prof=max(mx_prof,max(abs(oracle-q))); mx_ref=max(mx_ref,max(abs(exact(case,case.time)-reference(case,case.time)))); ct+=1
print('off-protocol trajectories',ct,'max profile/reference differences',mx_prof,mx_ref)
for shape in ('hat','sine'):
 for phase in (0,64*2**53):
    case=Case(shape,64,1.,1.,phase,.375); q,m=solve(case,'minmod')
    print(shape,phase,m['linf'],max(abs(q-reference(case,case.time))))
