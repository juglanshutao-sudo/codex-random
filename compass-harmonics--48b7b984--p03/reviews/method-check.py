"""Exact sequence-weight recursion for the two scores, with an equal-size sensitivity analysis."""
import json
import math
import subprocess
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

root=Path(sys.argv[1]).resolve()
def run(*args):
    out=subprocess.check_output([sys.executable,str(root/'compass.py'),*map(str,args)])
    return json.loads(out)
steps=((1,0,1),(0,1,-1),(-1,0,1),(0,-1,-1))
def masses(n,probs):
    denom=math.lcm(*(x.denominator for x in probs))
    state={(0,0,0):1}
    for _ in range(n):
        nxt=Counter()
        for (x,y,z),weight in state.items():
            for (dx,dy,dz),p in zip(steps,probs):
                if p: nxt[x+dx,y+dy,z+dz]+=weight*int(p*denom)
        state=nxt
    d,a=Counter(),Counter()
    for (x,y,z),weight in state.items():
        d[x*x+y*y]+=weight
        a[abs(z)]+=weight
    return [{k:F(v,denom**n) for k,v in m.items()} for m in (d,a)]
def threshold(null,alpha):
    size=F()
    for score,p in sorted(null.items(),reverse=True):
        if size+p>alpha: return score,(alpha-size)/p
        size+=p
def power(alt,crit,gamma):
    return sum(w for s,w in alt.items() if s>crit)+gamma*alt.get(crit,0)
alpha=F(1,20)
for n in (3,12):
    null=masses(n,(F(1,4),)*4)
    rules=[threshold(m,alpha) for m in null]
    print('n',n,'randomized_boundary',[(s,str(g)) for s,g in rules])
    for m,(s,g) in zip(null,rules):
        assert power(m,s,g)==alpha
    for q in (F(1,2),F(3,4),F(7,8),F(1)):
        probs=(F(3,4)*q,F(1,8),F(3,4)*(1-q),F(1,8))
        alt=masses(n,probs)
        nonrandom=[power(m,s,0) for m,(s,g) in zip(alt,rules)]
        matched=[power(m,s,g) for m,(s,g) in zip(alt,rules)]
        result=run('power',n,*probs)
        assert nonrandom==[F(result[name]['power']) for name in ('direction','axis')]
        print(f'q={q} original D/A={float(nonrandom[0]):.6f}/{float(nonrandom[1]):.6f} '
              f'matched D/A={float(matched[0]):.6f}/{float(matched[1]):.6f}')
print('n=8 balanced',[(k,v.get('p')) for k,v in run('counts',4,0,4,0).items() if isinstance(v,dict)])
