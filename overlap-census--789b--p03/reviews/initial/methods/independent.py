"""Mixture over per-stratum allocations and two overlapping simple random subsets."""
from fractions import Fraction as F
from math import comb
from collections import defaultdict
import csv,pathlib
p=pathlib.Path.cwd()/'evidence/data'
allrows=list(csv.DictReader((p/'pmf.csv').open()))
def allocations(g,h,a,pa,pb):
 d={}
 for k in range(max(0,a-h),min(g,a)+1):
  d[k]=comb(g,k)*comb(h,a-k)*pa**k*(1-pa)**(g-k)*pb**(a-k)*(1-pb)**(h-a+k)
 return {k:w/sum(d.values()) for k,w in d.items() if w}
def hyper(n,a,b):
 return {r:F(comb(a,r)*comb(n-a,b-r),comb(n,b)) for r in range(max(0,a+b-n),min(a,b)+1)}
seen=0
for m in csv.DictReader((p/'summary.csv').open()):
 N,g,a,b=[int(m[k]) for k in ('N','group_A','first','second')];h=N-g
 A=allocations(g,h,a,F(m['p1A']),F(m['p1B']));B=allocations(g,h,b,F(m['p2A']),F(m['p2B'])); pred=defaultdict(F)
 for i,pi in A.items():
  for j,pj in B.items():
   for k,pk in hyper(g,i,j).items():
    for l,pl in hyper(h,a-i,b-j).items(): pred[k+l]+=pi*pj*pk*pl
 rows={int(r['overlap']):r for r in allrows if r['case']==m['case']};assert pred=={k:F(r['probability']) for k,r in rows.items()};seen+=len(rows)
 cov=sum(w for k,w in pred.items() if sum(v for i,v in hyper(N,a,b).items() if i<=k)>=F(1,40) and sum(v for i,v in hyper(N,a,b).items() if i>=k)>=F(1,40));assert cov==F(m['coverage95'])
 print(m['case'],len(rows),round(float(cov),5))
print('exact matched mass rows:',seen)
