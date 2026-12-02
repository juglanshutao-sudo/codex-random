"""Run from the frozen Capture Band root; the custom experiment uses a temporary folder."""
import csv,itertools,json,math,sys
from fractions import Fraction as F
from statistics import NormalDist
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
scratch = TemporaryDirectory()
folder = Path(scratch.name)
exhaustive = folder / 'exhaustive'
subprocess.run([sys.executable,'-B','capture.py','--n','3','--b','4','--level','.6','--p','0','1/9','1/3','1/2','2/3','1','--runs','18','--out',str(exhaustive)],check=True)
n=3; b=4; alpha=F(2,5); lo=math.ceil(b*alpha/2)-1; hi=math.ceil(b*(1-alpha/2))-1
def pmf(n,p,j): return math.comb(n,j)*p**j*(1-p)**(n-j)
truths=[F(0),F(1,9),F(1,3),F(1,2),F(2,3),F(1)]
xs=[]; maximum=0.
for x in range(4):
  inner=[pmf(n,F(x,n),i) for i in range(n+1)]
  for bag in itertools.product(range(4),repeat=b):
    sv=sorted(bag); mass=math.prod(inner[i] for i in bag); xs.append((x,mass,sv[lo],sv[hi]))
lookup={(F(r['p']),r['method']):r for r in csv.DictReader((exhaustive/'coverage.csv').open()) if r['method']!='simulation'}
for p in truths:
  cover=sum(mass*pmf(n,p,x)*(l<=n*p<=h) for x,mass,l,h in xs)
  width=sum(mass*pmf(n,p,x)*F(h-l,n) for x,mass,l,h in xs)
  ref=lookup[p,'finite-bootstrap']
  maximum=max(maximum,abs(float(cover)-float(ref['coverage'])),abs(float(width)-float(ref['expected_width'])))
  print('p',str(p),'cover',str(cover),'width',str(width))
print('max abs error',maximum,'joint terms per truth',len(xs))
assert maximum < 1e-13
rows=list(csv.DictReader(open('evidence/main/coverage.csv')))
ideal={(int(r['n']), F(r['p'])):float(r['coverage']) for r in rows if r['method']=='ideal-bootstrap'}
z=NormalDist().inv_cdf(.975); max_score_error=0
for r in rows:
 if r['method']!='wilson': continue
 n=int(r['n']);p=F(r['p']); q=float(p)
 ref=sum(pmf(n,p,i) for i in range(n+1) if (i-n*q)**2<=z*z*n*q*(1-q))
 max_score_error=max(max_score_error,abs(float(ref)-float(r['coverage'])))
print('max score error',max_score_error)
p=F(1,100); xzero=(1-p)**8
print('p=.01 n=8 zero mass',float(xzero),'ideal',ideal[8,p])
assert max_score_error<1e-14
