import csv, itertools, json, sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
root=Path(sys.argv[1]);table=json.loads((root/'evidence/study/report.json').read_text())['domain_rows']
def witness(rows,bound):
    states={(0,0,0)}
    ideal=[0]*3
    for w in rows:
        ideal=[q+x for q,x in zip(ideal,w)]
        states={tuple(x+int(j==i) for j,x in enumerate(s)) for s in states for i in range(3)
                if w[i]>0 and all(abs(4*(s[j]+int(j==i))-ideal[j])<=bound for j in range(3))}
    return bool(states)
def score(rows,debt):
    allocations=[0]*3; ideals=[0]*3;peak=0
    for w in rows:
        ideals=[a+b for a,b in zip(ideals,w)]
        rank=[ideals[i]-4*allocations[i] if debt else w[i] for i in range(3)]
        win=max([i for i,x in enumerate(w) if x],key=rank.__getitem__)
        allocations[win]+=1
        peak=max(peak,*[abs(4*a-b) for a,b in zip(allocations,ideals)])
    return peak
hist=Counter()
rdr=csv.DictReader((root/'evidence/study/domain.csv').open())
seen=set()
for r in rdr:
    ix=tuple(int(r[x]) for x in ('t1','t2','t3'));assert ix not in seen;seen.add(ix)
    rows=[table[i] for i in ix];debt=score(rows,True); h=score(rows,False)
    optimal=next(b for b in range(debt+1) if witness(rows,b))
    for k,v in [('hamilton_peak',h),('debt_peak',debt),('offline_peak',optimal),('oracle_peak',optimal)]:
        assert F(r[k])==F(v,4)
    hist[F(debt-optimal,4)]+=1
assert seen==set(itertools.product(range(15),repeat=3))
print('histogram',hist)
