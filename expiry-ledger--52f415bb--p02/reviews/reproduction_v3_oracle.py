"""Re-evaluate frozen policies with an independent sparse map of individual shelf lives."""
from dataclasses import replace
from collections import defaultdict
from pathlib import Path
import csv,sys
sys.path.insert(0,str(Path.cwd()))
from ledger import Scenario,Ledger
from experiment import fit
base=Scenario.read('examples/default.json')
def decide_scaled(scale):
 original=replace(base,cap=2,life=2,days=9,liquidation=True)
 s=replace(original,**{k:scale*getattr(original,k) for k in ('purchase','shortage','holding','expiry')})
 return [(t,m@s.weights()/scale) for t,a,m in fit(Ledger(s)).values()]
ref=decide_scaled(1)
for scale in [1e-13,1e-7,1e4,1e11]:
 vals=decide_scaled(scale);print('currency',scale,vals)
 for (t,c),(u,d) in zip(vals,ref):assert t==u and abs(c-d)<1e-10
table=list(csv.DictReader(open(sys.argv[1])));maxerr=0
for trained in [.1,.5,.9]:
 model=Ledger(replace(base,persistence=trained));policies=fit(model)
 for row in (r for r in table if float(r['training_persistence'])==trained):
  true=float(row['actual_persistence']);name=row['policy'];rules=policies[name][1]
  states={((),0):.5,((),1):.5}; cost=lost=waste=0.
  for day in range(base.days):
   after=defaultdict(float)
   for (stock,r),v in states.items():
    ages=tuple(stock.count(a) for a in range(1,base.life+1))
    q=int(rules[day][r*model.n+int(ages@model.weights)])
    cost+=v*q*base.purchase
    for d,pr in zip(base.demand[r],base.probabilities[r]):
     rest=stock[d:];expired=rest.count(1);surv=tuple(a-1 for a in rest if a>1); shortage=max(0,d-len(stock));vol=v*pr
     lost+=vol*shortage;waste+=vol*expired;cost+=vol*(shortage*base.shortage+expired*base.expiry+len(surv)*base.holding)
     nxt=surv+(base.life,)*q;after[nxt,r]+=vol*true;after[nxt,1-r]+=vol*(1-true)
   states=after
  for k,v in [('cost',cost),('lost_units',lost),('expired_units',waste)]:maxerr=max(maxerr,abs(float(row[k])-v))
assert maxerr<1e-9
print('27 independent unit-life distributions, max error cost / lost / wasted',maxerr)
