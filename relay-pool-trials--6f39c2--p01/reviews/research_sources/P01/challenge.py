"""Validate a published external row and test the claimed need for close estimates."""
from fractions import Fraction as F
from pathlib import Path
import csv
import sys
base = Path(sys.argv[1])
def cost(k, p, rho):
    return F(1) if k == 1 else 1 + k * (1 - (1-p)*(1-p*(1-rho))**(k-1))
def optimal(n, cap, p, rho):
    values = [(F(0), ())]
    for t in range(1,n+1):
        c,k = min((values[t-i][0]+cost(i,p,rho),i) for i in range(1,min(t,cap)+1))
        values.append((c,values[t-k][1]+(k,)))
    return values[-1]
p=F(1,20)
true=F(9,10)
for rho,k0,v0 in [(F(0),5,0.4262),(true,15,0.1810)]:
    rel,k = min((cost(k,p,rho)/k,k) for k in range(1,129))
    assert k==k0 and round(float(rel),4)==v0
    print(f'Lin Tables III/IV p=0.05 rho={float(rho)} ideal pool={k} normalized cost={float(rel):.8f}')
costs = []
for assumed in (F(0),F(2,5),true):
    plan=optimal(193,32,p,assumed)[1]
    evaluation=sum(cost(k,p,true) for k in plan)
    costs.append(evaluation)
    print(f'true=0.9 assumed={float(assumed)} finite calls={float(evaluation):.8f}')
saving = 1-costs[1]/costs[0]
print(f'error of 0.5 gives {100*float(saving):.5f}% saving vs independence')
assert saving>F(1,10)
with (base/'evidence/conditions.csv').open() as f:
    rows=list(csv.DictReader(f))
assert len(rows)==12
high=[r for r in rows if float(r['rho'])>=.75]
print(f'high passing={sum(float(r["relative_saving"])>=.1 for r in high)}/{len(high)}')
