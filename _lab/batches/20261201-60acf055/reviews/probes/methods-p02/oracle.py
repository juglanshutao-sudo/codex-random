from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import csv, sys

root=Path(sys.argv[1]); seq=[1]
while len(seq)<64: seq=seq+seq+[2*seq[-1]]
def score(pmf, d, c, caps):
    @lru_cache(None)
    def branch(left,i):
        if left<=0 or i==len(caps): return F(0)
        work=min(left,caps[i])
        return sum(p*(1 if runtime<=work else branch(left-work-c,i+1)) for runtime,p in pmf)
    return branch(d,0)
with (root/'evidence/grid.csv').open() as f: rows=list(csv.DictReader(f))
pmfs={}
for path in (root/'examples').glob('*.csv'):
    with path.open() as f: pmfs[path.stem]=[(int(q['time']),F(q['probability'])) for q in csv.DictReader(f)]
counts=Counter()
for q in rows:
    d,c=int(q['deadline']),int(q['cost']); pmf=pmfs[q['distribution']]
    scores=[score(pmf,d,c,caps) for caps in [[d],[4]*d,[2*x for x in seq]]]
    fixed=[score(pmf,d,c,[h]*d) for h in range(1,d+1)]
    assert scores==[F(q[k]) for k in ['never','fixed','luby']]
    assert max(fixed)==F(q['fixed_oracle'])
    assert [i+1 for i,v in enumerate(fixed) if v==max(fixed)]==list(map(int,q['best_cuts'].split('|')))
    counts[q['distribution'], 'win' if scores[-1]>scores[0] else 'loss' if scores[-1]<scores[0] else 'tie']+=1
print('verified rows',len(rows), sorted(counts.items()))
for ts in combinations(range(1,12),3):
    pmf=list(zip(ts,[F(1,4),F(1,2),F(1,4)]))
    for d in range(4,13):
        for c in range(3):
            @lru_cache(None)
            def best(n):
                if n<=0: return F(0),[]
                return max((sum(p*(1 if t<=h else best(n-h-c)[0]) for t,p in pmf), [h]+best(n-h-c)[1]) for h in range(1,n+1))
            fixed=max(score(pmf,d,c,[h]*d) for h in range(1,d+1))
            if best(d)[0]>fixed:
                print('off-grid PMF',pmf,'D,c',d,c,'fixed',fixed,'best varying',best(d)); sys.exit()
