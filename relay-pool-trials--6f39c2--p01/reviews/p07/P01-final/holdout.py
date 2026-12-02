"""Independent evaluation; no imported project functions. Run from the pinned project."""
import csv,random,statistics,math
from collections import Counter
from decimal import Decimal as D, getcontext
from pathlib import Path
getcontext().prec=70
def costs(p,r):
    a,b=D(1)-D(p),1-D(p)*(1-D(r))
    return [D(0),D(1)]+[1+k*(1-a*b**(k-1)) for k in range(2,33)]
def layout(p,r):
    unit=costs(p,r); states={0:(D(0),())}
    for pos in range(193):
        base,seq=states[pos]
        for k in range(1,min(32,193-pos)+1):
            val=base+unit[k]; nxt=pos+k
            if nxt not in states or val<states[nxt][0]:
                states[nxt]=(val,seq+(k,))
    return states[193][1]
def history(rng,p,r,h):
    rows=[]
    for _ in range(h):
        seq=[int(rng.random()<p)]
        for _ in range(192):
            redraw=rng.random()>=r
            seq.append(int(rng.random()<p) if redraw else seq[-1])
        rows.append(seq)
    return rows
def fit(rows):
    n=sum(map(len,rows))
    c=Counter((i,j) for row in rows for i,j in zip(row,row[1:]))
    assert sum(c.values())==len(rows)*192
    prev0=c[0,0]+c[0,1]; prev1=c[1,0]+c[1,1]
    return (sum(map(sum,rows))+.5)/(n+1),max(0.,1-(c[0,1]+.5)/(prev0+1)-(c[1,0]+.5)/(prev1+1))
def price(plan,p,r):
    unit=costs(p,r)
    return float(sum(unit[k] for k in plan))
def realized(plan,truth):
    calls=pos=0
    for k in plan:
        positive=any(truth[pos:pos+k]);pos+=k
        calls+=1 + (k if k>1 and positive else 0)
    return calls
registered=list(csv.DictReader(open("evidence/calibration.csv")))
p,r=.05,.75
for h in (1,4,16):
    trained=[]; baseline=[]
    for i in range(48):
        past=history(random.Random(f'calibration/{p}/{r}/{h}/{i}'),p,r,h)
        phat,rhat=fit(past); a,b=layout(phat,rhat),layout(phat,0)
        trained.append(price(a,p,r)); baseline.append(price(b,p,r))
    row=next(z for z in registered if float(z['p'])==p and float(z['rho'])==r and int(z['historical_batches'])==h)
    ta,ba=statistics.mean(trained),statistics.mean(baseline)
    assert abs(ta-float(row['estimated_calls']))<1e-11
    assert abs(ba-float(row['iid_estimated_p_calls']))<1e-11
    print("independent calibration",h,ta,ba)
# Physically independent fresh batch stream, with different estimator/training/holdout seeds.
rng=random.Random(81131);past=history(rng,p,r,4);phat,rhat=fit(past)
a,b=layout(phat,rhat),layout(phat,0)
hold=random.Random(42891)
delta=[]
for truth in history(hold,p,r,4096):
    delta.append(realized(b,truth)-realized(a,truth))
mean=statistics.mean(delta); se=statistics.stdev(delta)/math.sqrt(len(delta))
target=price(b,p,r)-price(a,p,r)
assert abs(target-mean)<4*se
print("independent holdout",len(delta),"expect",target,"observed",mean,"SE",se)
