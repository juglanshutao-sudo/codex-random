"""Scalar Fourier oracle for the integer-cycle costs skipped by the sparse grid."""
import math
n,t,k=128,.008,1
lam=4*n*n*math.sin(math.pi*k/n)**2
h=.5/n**2
for tol in (.01,.0001):
 for meth, params in [('Euler',[(1,0)]),('STS',[(s,v) for s in (4,8) for v in (.001,.02,.08)])]:
  opts=[]
  for s,v in params:
   ds=[h] if s==1 else [h/(1+v-(1-v)*math.cos(math.pi*(j+.5)/s)) for j in range(s)]
   for m in range(math.ceil(t/sum(ds)),2000):
    gain=math.prod(1-lam*t*d/(m*sum(ds)) for d in ds)**m
    if abs(gain-math.exp(-lam*t))<=tol:
     opts.append((m*s,s,v,m));break
  print(tol,meth,min(opts))
