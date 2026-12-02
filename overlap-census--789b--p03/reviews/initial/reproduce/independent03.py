from csv import DictReader
from collections import defaultdict
from fractions import Fraction as F
from math import comb
from pathlib import Path
root=Path.cwd()
def groupdraw(n,a,b):
    return {j:F(comb(a,j)*comb(n-a,b-j),comb(n,b)) for j in range(max(0,a+b-n),min(a,b)+1)}
def alloc(A,B,size,p,q):
    weights={}
    for k in range(max(0,size-B),min(size,A)+1):
        s=size-k
        w=comb(A,k)*comb(B,s)*p**k*(1-p)**(A-k)*q**s*(1-q)**(B-s)
        if w: weights[k]=w
    return {k:w/sum(weights.values()) for k,w in weights.items()}
rows=list(DictReader((root/'evidence/data/pmf.csv').open()))
summaries=list(DictReader((root/'evidence/data/summary.csv').open()))
for row in summaries:
    name=row['case']; N,A,a,b=map(int,(row[k] for k in ('N','group_A','first','second'))); B=N-A
    x,y,z,t=(F(row[k]) for k in ('p1A','p1B','p2A','p2B'))
    pm=defaultdict(F)
    for k,u in alloc(A,B,a,x,y).items():
        for l,v in alloc(A,B,b,z,t).items():
            for r,q in groupdraw(A,k,l).items():
                for s,w in groupdraw(B,a-k,b-l).items():
                    pm[r+s]+=u*v*q*w
    assert pm=={int(h['overlap']):F(h['probability']) for h in rows if h['case']==name}
    expected=sum(p*(F((a+1)*(b+1),r+1)-1-N) for r,p in pm.items())
    assert expected==F(row['chap_bias_all'])
    def tailok(r):
        h=groupdraw(N,a,b)
        return min(sum(p for k,p in h.items() if k<=r),sum(p for k,p in h.items() if k>=r))>=F(1,40)
    ci=sum((p for r,p in pm.items() if tailok(r)),F(0))
    assert ci==F(row['coverage95'])
    print(name, 'p0/Chapman error/coverage',*(round(float(i),7) for i in (pm.get(0,0),expected,ci)))
print('exact rows',len(rows))
