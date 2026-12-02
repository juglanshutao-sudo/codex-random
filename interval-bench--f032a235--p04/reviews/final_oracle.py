"""Independent extreme-line replay with rational LOO moments and direct PMF correlation."""
from collections import Counter
from fractions import Fraction as F
from functools import cache
from pathlib import Path
from itertools import product
import csv
import sys
import numpy as np
from scipy.stats import beta

root=Path(sys.argv[1])
sample=np.load(root/'counts.npz')['case27']
H=512
@cache
def fitted(peers,n):
    rates=[F(x,n) for x in peers]
    m=sum(rates)/len(rates)
    if m in (0,1):
        return F(1,2), F(1,2)
    variance=sum((r-m)**2 for r in rates)/(len(rates)-1)
    correction=sum(r*(1-r)/(n-1) for r in rates)/len(rates)
    k=m*(1-m)/max(F(1,10**6),variance-correction)-1
    strength=max([2]+[i for i in (4,8,16) if i<=k])
    center=min(F(99,100),max(F(1,100),F(int(m*20+F(1,2)),20)))
    return center*strength,(1-center)*strength

@cache
def mass(a,b):
    vals=beta.cdf(np.arange(H+1)/H,float(a),float(b))
    return np.diff(vals)

@cache
def hit(a,b,c,d):
    cdf=np.cumsum(np.correlate(mass(c,d),mass(a,b),mode='full'))
    qlo,qhi=np.searchsorted(cdf,[.025-1e-12,.975+1e-12])
    return int((qlo-H)/H<=-.89<=(qhi-H+2)/H)

hits=Counter()
for old,new in sample:
    both=[]
    for counts,n in ((old,10),(new,25)):
        x=int(counts[-1])
        a,b=fitted(tuple(sorted(int(k) for k in counts[:-1])),n)
        both.append(((F(1,2)+x,F(1,2)+n-x),(a+x,b+n-x)))
    for i,j in product(range(2),repeat=2):
        hits[i,j]+=hit(*both[0][i],*both[1][j])
print("line 6, own peer moments and direct correlation, 20000 draws", sorted(hits.items()))
assert [hits[k] for k in ((0,0),(1,0),(0,1),(1,1))]==[19359,4433,72,9]
def read(name):
    with (root/name).open() as f: return list(csv.DictReader(f))
borrow=[r for r in read('cells.csv') if r['method']=='borrow']
baseline=[r for r in read('cells.csv') if r['method']=='newcombe']
tail=.05/len(borrow)
summary=Counter()
for row in borrow:
    x,n=int(row['hits']),int(row['reps'])
    l=beta.ppf(tail,x,n-x+1) if x else 0
    u=beta.isf(tail,x+1,n-x) if x<n else 1
    assert max(abs(l-float(row['lower'])),abs(u-float(row['upper'])))<1e-12
    summary['upper below' if u<.93 else 'lower above' if l>=.93 else 'unresolved']+=1
    if row['scenario']=='extreme' and row['line']=='6':
        print("extreme limits",l,u)
print("simultaneous decision",dict(summary),'width ratio',sum(float(r['width']) for r in borrow)/sum(float(r['width']) for r in baseline))
for method in ('newcombe','agresti_caffo','jeffreys'):
    subset=[r for r in read('exact_baselines.csv') if r['method']==method]
    assert len(subset)==168 and all(r['within_bounds']=='1' for r in subset)
    print(method,'minimum exact',min(float(r['exact_coverage']) for r in subset))
