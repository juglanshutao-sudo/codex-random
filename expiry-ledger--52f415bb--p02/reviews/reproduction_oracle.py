"""Independent exact fractional unit inventory recursion; verify every state/action."""
from functools import cache
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from ledger import Ledger,Scenario
n=0; ties=0; maxerr=0
for L in [1,2,3]:
 for sticky in [F(0),F(2,3),F(1)]:
  for liquid in [True,False]:
   H=5;cap=2;dem=[[0,2],[1,3]];probs=[[F(1,3),F(2,3)],[F(3,4),F(1,4)]]
   case=Scenario(L,cap,H,float(sticky),dem,[[float(p) for p in row] for row in probs],1,.25,4,3,liquid)
   model=Ledger(case); v,rules=model.solve()
   @cache
   def Q(days,reg,stock):
    costs=[]
    for q in range(cap+1 if days>1 else 1):
     e=F(q)
     for d,p in zip(dem[reg],probs[reg]):
      life_list=sorted([age for age,c in enumerate(stock,1) for _ in range(c)])[d:]
      survivors=[a-1 for a in life_list if a>1]
      cost=4*max(0,d-sum(stock))+3*life_list.count(1)+F(len(survivors),4)
      if days==1:cost+=3*len(survivors)*liquid
      else:
       tomorrow=tuple(survivors.count(a) for a in range(1,L))+(q,)
       cost+=sticky*min(Q(days-1,reg,tomorrow))+(1-sticky)*min(Q(days-1,1-reg,tomorrow))
      e+=p*cost
     costs.append(e)
    return costs
   start=sum(min(Q(H,r,(0,)*L)) for r in (0,1))/2
   maxerr=max(maxerr,abs(float(start)-v))
   for h,reg,st in product(range(1,H+1),(0,1),product(range(cap+1),repeat=L)):
    q=rules[H-h][reg*model.n+int(st@model.weights)]
    a=Q(h,reg,st)
    assert a[q]==min(a),(L,sticky,liquid,h,reg,st,a,int(q))
    n+=1;ties+=a.count(min(a))>1
print('states',n,'exact ties',ties,'max absolute optimal value error',maxerr)
