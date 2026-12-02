import csv,sys
import numpy as np
from functools import lru_cache
from fractions import Fraction as F
from pathlib import Path
path=Path(sys.argv[1])
rows=list(csv.DictReader((path/'candidates.csv').open()))
@lru_cache(None)
def survived(f,n,phases):
    if n=='off':return 1.0
    k=int(n)
    v=np.zeros(k)
    v[0]=1
    for p,t in phases:
        Q=np.zeros((k,k))
        for i in range(k):
            low=max(i-1,0) if f=='cusum' else 0
            Q[i,low]+=1-p
            up=i+(2 if f=='cusum' else 1)
            if up<k: Q[i,up]+=p
        v=v@np.linalg.matrix_power(Q,t)
    return sum(v)
mx=0
for r in rows:
    f,n=r['family'],r['threshold']
    p,t=float(F(r['p'])),int(r['length'])
    N=((.1,40),); A=((.1,10),); B=A+((p,t),); C=B+((.1,30-t),)
    null,enter,leave,end=[survived(f,n,q) for q in (N,A,B,C)]
    ref={'null_fa':1-null,'early':1-enter,'entered':enter,'window':enter-leave,
         'conditional':(enter-leave)/enter,'late':leave-end,'no_alarm':end}
    mx=max(mx,*(abs(ref[k]-float(F(r[k]))) for k in ref))
print('1080 candidates, 7 probabilities each: maximum matrix-vs-exact error',mx)
for p,l in [(F(9,10),3),(F(2,5),12)]:
    def select(f,t):return next(r for r in rows if (F(r['p']),int(r['length']),r['family'],r['threshold'])==(p,l,f,t))
    a,b,c=select('run','3'),select('run','2'),select('cusum','6')
    w=(F(c['null_fa'])-F(a['null_fa']))/(F(b['null_fa'])-F(a['null_fa']))
    mix=lambda key:w*F(b[key])+(1-w)*F(a[key])
    assert mix('null_fa')==F(c['null_fa'])
    mixed=mix('window')/mix('entered')
    print('p,length',p,l,'same-risk lottery weight',float(w),'mixed-run, cusum, difference in percentage points',float(mixed),float(F(c['conditional'])),float(100*(mixed-F(c['conditional']))))
