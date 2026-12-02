import csv, math, statistics
from pathlib import Path
from model import FIXTURES, feasible_interval
lower,upper=feasible_interval()
rows=list(csv.DictReader(Path('reproduction/prefixes.csv').open()))
values=[float(r['fitted_rho']) for r in rows if r['train']=='80']
def gain(fit):
    gain=0
    for f in FIXTURES:
        h,a=f.home,f.away
        for i,j in ((0,0),(1,0),(0,1),(1,1)):
            prob=math.exp(-h-a)*h**i*a**j
            transfer=(-1 if i==j else 1)*math.exp(-h-a)*h*a
            ptrue=prob-.16*transfer
            gain+=ptrue*math.log1p(fit*transfer/prob)
    return gain/len(FIXTURES)
print('boundary',lower,upper,'80-match fits near endpoints',sum(min(abs(r-lower),abs(upper-r))<1e-7 for r in values))
for inset in [1e-6,1e-10,1e-14]:
    changed=[lower+inset if r-lower<1e-7 else upper-inset if upper-r<1e-7 else r for r in values]
    print(f'inset {inset:g} gain {statistics.mean(map(gain,changed)):+.8f}')
errors=[]
for f in FIXTURES:
    for r in values:
        d=[q-p for q,p in zip(f.low_probabilities(r),f.base)]
        errors.extend(abs(x) for x in (sum(d),d[0]+d[1],d[2]+d[3],d[0]+d[2],d[1]+d[3]))
print('max fitted mass/row/column drift',max(errors))
