import csv,sys,math,itertools,glob
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction as F
base = Path(__file__).resolve().parents[3]
for number in range(1, 5):
    sys.path.insert(0, str(next(base.glob(f'*--62de97--p{number:02}'))))
from study import sample
def rows(n):
 p=next(Path(base).glob(f'*--62de97--p{n:02d}'))
 return list(csv.DictReader((p/'evidence/trials.csv').open()))
p1=rows(1);errs=[]; gaps=defaultdict(list)
for r in p1:
 if r['family']!='complement':continue
 sizes=sample('complement',int(r['seed'])); assert sum(sizes)==6400 and all(sizes.count(v)==sizes.count(100-v) for v in set(sizes))
 gap=int(r['bins'])-64
 gaps[int(r['batch'])].append(gap)
print('P01 globally certified surplus:',{k:(min(v),sum(v)/len(v),max(v)) for k,v in gaps.items()})
from headway import analyze
def prob_ideal(h,q):
 t=sum(h); a,b=0.,max(h)
 for i in range(90):
  x=(a+b)/2
  if sum(min(x,y) for y in h)/t>=q:b=x
  else:a=x
 return b
worst=0; count=0
for n in range(1,6):
 for gs in itertools.product([1,2,5],repeat=n):
  d=analyze(list(gs),F(2,3),2,'uniform',F(1),F(0))
  new=list(map(F,d['shaped'].split())); h=[b-a for a,b in zip(new,[*new[1:],sum(gs)])]
  expected=sum(x*x for x in h)/(2*sum(h))
  assert expected==d['after_mean']
  worst=max(worst,abs(prob_ideal(h,.95)-float(d['after_p95'])))
  count+=1
print('P02 exact theoretical mean & max independent P95 error',count,worst)
import grid
pack=grid.read_palette(next(Path(base).glob('*--62de97--p03/intervals.csv')))
def search(n,rad):
 targets=[(r,w,grid.monzo(r),math.log2(float(r))) for r,w in pack]
 a0=round(n*math.log2(3)); b0=round(n*math.log2(5));scores=[]
 for a in range(a0-rad,a0+rad+1):
  b=4*a-4*n
  if abs(b-b0)>rad: continue
  errors=[round((u*n+v*a+z*b-n*l)*1200*1e6/n) for _,_,(u,v,z),l in targets]
  scores.append(max(abs(e)*item[1] for e,item in zip(errors,targets)))
 return min(scores,default=None)
n_diff=0
for n in range(1,73):
 sc=search(n,2);d=grid.experiment(n,2,F(81,80),pack); assert sc==d['methods'][-1]['max_weighted_microcents']
 n_diff+=int(search(n,8)<sc)
print('P03 radius 8 strictly improves N vs radius 2',n_diff)
from experiment import instance
from scipy.optimize import linear_sum_assignment
import numpy as np
gaps=defaultdict(list); worst=(0,None)
for r in rows(4):
 seed=int(r['instance']); f=r['family']; g=instance(f,seed)
 choices=list(g['preferences'].values()); slots=[s for s,c in g['capacity'].items() for _ in range(c)]
 cost=np.asarray([[(-100-int(a.index(s)==0)) if s in a else 2000 for s in slots]+[0]*len(choices) for a in choices])
 ri,ci=linear_sum_assignment(cost); val=-cost[ri,ci].sum();max_n,max_first=divmod(val,100)
 assert max_n==int(r['augment_matched'])
 gap=max_first-int(r['augment_first']);gaps[f].append(gap)
 worst=max(worst,(gap,(f,seed,int(r['priority'])))) if gap>0 else worst
print('P04 first-choice shortfall vs cardinality-constrained oracle',{f:(sum(v)/len(v),max(v)) for f,v in gaps.items()},worst)
