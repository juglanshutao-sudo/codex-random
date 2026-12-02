from fractions import Fraction as F
from collections import defaultdict
from functools import cache
from pathlib import Path
from itertools import product
from math import comb
import csv
root=Path.cwd(); rows=list(csv.DictReader((root/'evidence/odds-surface.csv').open()))
def alloc(w):
 a=[comb(12,k)*comb(12,8-k)*w**k for k in range(9)]
 return [v/sum(a) for v in a]
@cache
def hyper(n,a,b):
 return {r:F(comb(a,r)*comb(n-a,b-r),comb(n,b)) for r in range(max(0,a+b-n),min(a,b)+1)}
@cache
def convolution(i,j):
 v=defaultdict(F)
 for k,p in hyper(12,i,j).items():
  for l,q in hyper(12,8-i,8-j).items(): v[k+l]+=p*q
 return v
H=hyper(24,8,8);inside={r for r in H if min(sum(w for k,w in H.items() if k<=r),sum(w for k,w in H.items() if k>=r))>=F(1,40)}
O=sorted(map(F,'1/27 1/9 1/3 2/3 1 3/2 3 9 27'.split()))
assert {(F(r['first_odds']),F(r['second_odds'])) for r in rows}==set(product(O,repeat=2)) and len(rows)==81
def marg(weights):
 a=sum(k*p for k,p in enumerate(weights))/12;b=F(8,12)-a;return a*(1-b)/(b*(1-a))
m={};count=0
for row in rows:
 w,v=map(F,[row['first_odds'],row['second_odds']]); A=alloc(w);B=alloc(v);pmf=defaultdict(F)
 for i,pi in enumerate(A):
  for j,pj in enumerate(B):
   for r,p in convolution(i,j).items():pmf[r]+=pi*pj*p
 assert sum(pmf.values())==1;count+=len(pmf);margA=marg(A);cov=sum(p for r,p in pmf.items() if r in inside);bias=sum(p*(F(81,1+r)-25) for r,p in pmf.items())
 assert (margA,cov,bias,pmf[0])==tuple(F(row[k]) for k in ['conditional_first_odds','coverage','chapman_bias','zero_overlap'])
 m[w,v]=(margA,marg(B),cov,bias,pmf[0])
assert all((r[1],r[0],*r[2:])==m[v,w] for (w,v),r in m.items())
for z in (1,3,9,27):print(z,'conditional marginal odds',float(m[z,z][0]),'coverage %',float(100*m[z,z][2]))
print('independently matched cells:',len(m),'masses:',count,'fields checked:',4*len(m))
