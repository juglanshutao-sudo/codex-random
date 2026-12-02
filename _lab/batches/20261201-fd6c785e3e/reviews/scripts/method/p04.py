"""Run in P04; CDF midpoint quadrature of univariate noise and independently reconstructed primary."""
import csv,json,math
from collections import defaultdict
from statistics import NormalDist
import numpy as np
from scipy.special import ndtri
L=65536
z=ndtri((np.arange(L)+.5)/L)
c=ndtri(.975)
cache={}
maxerr=0; minwide=1; worst=None
with open("evidence/full/counts.csv") as stream:
 for row in csv.DictReader(stream):
    r,b,s,h,f=(float(row[k]) for k in ("r","bias","sd","h","phase"))
    m=row['method']; key=(r,b,s,h,f,m)
    if key in cache: continue
    y=(z*s+b if not h else h*(np.rint((z*s+b)/h+f)-f))+r
    if m=="delta":
        ok=y>0
        masks=(ok & (np.abs(y*(y-r))<=c*r), np.zeros(L,bool),~ok,np.zeros(L,bool),ok)
    else:
        R=c+(h/2 if m=="expanded" else 0)
        masks=(np.abs(y-r)<=R, y+R<=0, np.zeros(L,bool), (y+R>0)&(y-R<=0), y-R>0)
    rates={s:v.mean() for s,v in zip(("hit","empty","withheld","unbounded","finite"),masks)}
    cache[key]=rates
    for q,v in rates.items():
        err=abs(v-float(row["oracle_"+q]))
        if err>maxerr: maxerr=err; worst=(key,q)
    if m=="expanded":
        minwide=min(minwide,rates["hit"])
print("396 condition-method cells",len(cache),"max quadrature-oracle difference",float(maxerr),"worst",worst,"minimum expanded coverage",float(minwide))
assert maxerr<2/L
rows=[]
with open("evidence/full/paired.csv") as stream:
 for row in csv.DictReader(stream):
    if (row['noise'],float(row['r']),float(row['h']),row['comparator'])==('nominal',2.,0.,'delta'):
        rows.append([int(row[k]) for k in ('both','inverse_only','comparator_only','neither')])
a,b,c_,d=np.sum(rows,axis=0)
k=np.array((a,b,c_,d)); n=np.sum(k)
pI=(a+b)/n; pD=(a+c_)/n
flags=np.array([[1,1],[1,0],[0,1],[0,0]])
stat=[]
for s in ((1,-1),(-1,-1)):
    v=flags@np.array(s)
    mu=(k@v)/n
    var=(k@((v-mu)**2))/(n-1)
    stat.append(mu+(1.9 if s[0]==-1 else 0)-ndtri(.975)*math.sqrt(var/n))
bound=min(stat)
print("joint",k.tolist(),"inverse",pI,"delta",pD,"abs gain",abs(.95-pD)-abs(.95-pI),"lower",bound)
claimed=json.load(open("evidence/full/summary.json"))["primary"]
assert abs(claimed['gain_lower_95']-bound)<1e-12
