from pathlib import Path
import sys,csv,math
import numpy as np
from scipy.linalg import solve,svdvals,eigvalsh
sys.path.insert(0,str(Path.cwd()))
from axis import Grid,Relax
from subspace import high_basis,analyze
from spectrum import measure
def csvrows(p):return list(csv.DictReader(open(p)))
for n in [9,10]:
 m=(n+1)//4
 modes=[(1,1),(n,1),(1,n),(n,n),(m,3*m),(3*m,m)]
 ratios=[1-2/3*(1-(math.cos(p*math.pi/(n+1))+math.cos(q*math.pi/(n+1))/64)/(1+1/64)) for p,q in modes]
 expected=np.sqrt(np.mean(np.square(ratios)))
 cli=next(r for r in csvrows('/tmp/replay-v3/n9/traces.csv') if r['case']=='mesh-8' and r['method']=='point' and r['sweep']=='1' and r['n']==str(n))
 assert abs(expected-float(cli['error_ratio']))<1e-12
 print('mixed',n,expected,cli['error_ratio'])
for filename in ['probes.csv','summary.csv','traces.csv','payback.csv','subspace.csv','spectrum.csv']:
 ref=csvrows(Path('evidence')/filename);re=csvrows(Path('/tmp/replay-v3/axis')/filename)
 assert len(ref)==len(re)
 for a,b in zip(ref,re):
  for k in a:
   if a[k]!=b[k]:assert np.isclose(float(a[k]),float(b[k]),rtol=1e-8,atol=1e-10),(filename,k,a[k],b[k])
 print(filename,len(ref),'match')
# Construct independent global matrix in row-major order using neighbor offsets, independent sine columns, no solver stencils reused.
for n,angle,stretch,contrast in [(31,45,1,64),(10,17.25,1.7,19)]:
 a=math.radians(angle);v=np.array([math.cos(a),math.sin(a)])
 K=np.eye(2)+(contrast-1)*np.outer(v,v);D=K[0,0];E=K[1,1]/stretch**2;C=K[1,0]/(2*stretch)
 A=np.zeros((n*n,n*n))
 for i in range(n*n):
  y,x=divmod(i,n)
  for dx,dy,c in [(0,0,2*(D+E)),(1,0,-D),(-1,0,-D),(0,1,-E),(0,-1,-E),(1,1,-C),(-1,-1,-C),(1,-1,C),(-1,1,C)]:
   if 0<=x+dx<n and 0<=y+dy<n:A[i,(y+dy)*n+x+dx]=c
 S=np.sin(np.outer(np.arange(1,n+1),np.arange(1,n+1))*np.pi/(n+1))*np.sqrt(2/(n+1))
 Q=np.stack([np.kron(S[:,q-1],S[:,p-1]) for p in range(1,n+1) for q in range(1,n+1) if 2*max(p,q)>=n+1],axis=1)
 for method in ('point','line-x','line-y'):
  idx=np.arange(n*n); group={'point':idx,'line-x':idx//n,'line-y':idx%n}[method]
  M=A*(group[:,None]==group)
  TQ=Q-2/3*solve(M,A@Q,assume_a='pos');sigma=svdvals(TQ)[0];rho=max(abs(1-2/3*eigvalsh(A,M)))
  g=Grid(n,stretch,contrast,angle);prod=analyze(Relax(g,method),high_basis(n))[0]['subspace_norm'];prod_rho=measure(g,method)['spectral_radius']
  print(n,angle,method,round(sigma,8),round(rho,8))
  assert max(abs(prod-sigma),abs(prod_rho-rho))<1e-10
