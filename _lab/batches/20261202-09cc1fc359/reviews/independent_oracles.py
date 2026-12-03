from pathlib import Path
import itertools as it,sys,math,random,json,subprocess as sp,os,cmath
from fractions import Fraction as F
import numpy as np
n=int(sys.argv[1]); rng=random.Random(7209)
if n==1:
 from sampler import Sampler,CountedRandom
 from collections import Counter
 vals=[]
 for m in ('dp','window','whole'):
  from scipy.stats import chisquare
  run=Sampler(6,2,F(3,4),m,'exact').draw(CountedRandom(7709),22000,2000000)
  c=Counter(map(tuple,run['samples']));assert len(c)==11 and all(sum(x)==6 for x in c)
  vals.append((m,len(c),run['attempts'],float(chisquare(list(c.values())).statistic)))
 print(vals)
if n==2:
 from model import validate,stationary,triples
 peaks=[]
 for i in range(60):
  t=np.array([[rng.randint(1,15) for k in range(6)] for _ in range(6)]);p,g=validate(t/t.sum(1)[:,None],[2,1,0,1,0,2])
  rho=stationary(p);joint=np.zeros((3,3,3))
  for x,y,z in it.product(range(6),repeat=3): joint[g[x],g[y],g[z]]+=rho[x]*p[x,y]*p[y,z]
  peaks.append(float(np.max(np.abs(joint-triples(p,g,rho)))))
 print('60 six-state microchains, max absolute triple mass error',max(peaks));assert max(peaks)<1e-14
if n==3:
 from stopping import odds_threshold,suffix_scores,optimal_value
 err=0
 for z in range(200):
  ps=[rng.choice((0,0.125,0.25,0.5,0.75,1)) for i in range(7)]
  w=[0.0]*7
  for xs in it.product([0,1],repeat=7):
   prob=math.prod(p if x else 1-p for x,p in zip(xs,ps))
   for j in range(7):w[j]+=prob*(sum(xs[j:])==1)
  a=suffix_scores(ps)[0];err=max(err,abs(optimal_value(ps)-max(w)),abs(w[odds_threshold(ps)]-max(w)),max(abs(i-j) for i,j in zip(a,w)))
 print('200 trials x 128 complete paths x 7 suffixes, maximum error',err);assert err==0
if n==4:
 from cuts import parse_case,run
 m=total=0
 for s in range(65):
  edges=[[i,j,rng.randint(0,4)] for i,j in it.combinations(range(6),2) if j==i+1 or rng.random()<.42]
  a,b,c=rng.choice(edges);new=rng.randint(0,7);q=list(it.permutations(range(6),2));g,u,qq=parse_case(dict(n=6,edges=edges,update=[a,b,new],queries=list(map(list,q))))
  answers,_=run(g,u,qq,'all')
  for (h,t),ans in zip(q,answers):
   expected=min(sum((new if (x,y)==(a,b) else w) for x,y,w in edges if ((S>>x)^(S>>y))&1) for S in range(64) if (S>>h)&1 and not (S>>t)&1)
   total+=1;m+=ans.value!=expected
 print('ordered queries checked',total,'disagreements',m);assert m==0
if n==10:
 from bragg import Cell,factors,TRANSLATIONS
 worst=0
 for k in range(150):
  typ=rng.choice(('P','I','F'));sites=[(tuple(rng.randrange(4) for _ in range(3)),F(rng.randint(1,5),7)) for _ in range(3)]
  g=tuple(rng.randint(-8,8) for _ in range(3));cell=Cell(typ,tuple(sites));_,_,amp=factors(cell,g)
  direct=sum(float(w)*cmath.exp(1j*math.pi/2*sum((i+j)*h for i,j,h in zip(atom,trans,g))) for trans in TRANSLATIONS[typ] for atom,w in sites)
  worst=max(worst,abs(complex(*amp)-direct))
 print('150 random weighted 3-site structures, signed indices; max amplitude delta',worst);assert worst<1e-12
if n==11:
 from nyquist import Loop,estimate
 counts={}
 for a in [-3,-1,-.2,.2,1,3]:
  for k in [-5,-3,-1,-.2,0,.2,1,3,5]:
   # Closed-loop root for L=1/(s+a) is -(a+k).
   rr,_=estimate(Loop.build([1],[1,a]),k,.005,30,64,'adaptive')
   st=rr['status'];counts[st]=counts.get(st,0)+1
   if rr['status'] in ('stable','unstable'):assert a+k!=0 and rr['z_est']==int(a+k<0),(a,k,rr)
 print('54 signed first order gain cases,',counts)
