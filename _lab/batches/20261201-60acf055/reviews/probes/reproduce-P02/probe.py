import csv, pathlib, sys
from fractions import Fraction as F
from functools import cache
d=pathlib.Path(sys.argv[1])
with (d/'grid.csv').open() as f: rows=list(csv.DictReader(f))
blocks=[1]
while len(blocks)<32: blocks=blocks+blocks+[2*blocks[-1]]
pmfs={'geometric':[(t,F(3,4)**(t-1)*(F(1,4) if t<12 else 1)) for t in range(1,13)],
      'bimodal':[(2,F(1,3)),(15,F(2,3))],'constant':[(7,F(1))]}
def branch(pmf,D,c,caps):
    @cache
    def go(i,remaining):
        if remaining<=0: return F(0)
        cap=caps[i]
        return sum(p*(1 if t<=min(remaining,cap) else
            go(i+1,remaining-cap-c) if cap+c<remaining else 0) for t,p in pmf)
    return go(0,D)
total=0
for r in rows:
    d,c,cut,k=(int(r[f]) for f in ('deadline','cost','cut','scale'))
    buf=[d]*(d+1); pmf=pmfs[r['distribution']]
    vals={'never':branch(pmf,d,c,buf),'fixed':branch(pmf,d,c,[cut]*(d+1)),'luby':branch(pmf,d,c,[k*x for x in blocks])}
    ks={q:branch(pmf,d,c,[q]*(d+1)) for q in range(1,d+1)};best=max(ks.values())
    assert all(F(r[key])==v for key,v in vals.items()) and F(r['fixed_oracle'])==best
    assert [int(x) for x in r['best_cuts'].split('|')]==[x for x,v in ks.items() if v==best]
    assert {x for x,v in vals.items() if v==max(vals.values())}==set(r['winners'].split('|'))
    total+=len(ks)+3
print('cells',len(rows),'strategy/threshold comparisons',total,'all passed')
