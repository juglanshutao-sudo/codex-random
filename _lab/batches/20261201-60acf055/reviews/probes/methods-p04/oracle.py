import csv,sys
from collections import defaultdict,Counter
from fractions import Fraction as F
from functools import cache
from pathlib import Path
from math import lcm

root=Path(sys.argv[1])
with (root/'candidates.csv').open() as f: cases=list(csv.DictReader(f))
@cache
def survive(probs, family, h):
    if h=='off': return F(1)
    h=int(h); scale=lcm(*(p.denominator for p in probs))
    # Terminal survival equals 1 in every live state. Work backwards to state 0.
    values=[1]*h+[0]
    for p in reversed(probs):
        a=int(scale*p)
        if family=='run':
            values=[a*values[i+1]+(scale-a)*values[0] for i in range(h)]+[0]
        else:
            values=[a*values[min(i+2,h)]+(scale-a)*values[max(i-1,0)] for i in range(h)]+[0]
    return F(values[0],scale**len(probs))
groups=defaultdict(list); wins=Counter()
for r in cases:
    p=F(r['p']); n=int(r['length']); family=r['family']; h=r['threshold']
    baseline=(F('0.10'),)*40
    probs=baseline[:10]+(p,)*n+baseline[10+n:]
    b,w,e=[survive(probs[:t],family,h) for t in (10,10+n,40)]
    expected=(1-survive(baseline,family,h),1-b,b,b-w,(b-w)/b,w/b,w-e,e)
    fields=('null_fa','early','entered','window','conditional','miss_conditional','late','no_alarm')
    assert expected==tuple(F(r[k]) for k in fields)
    groups[p,n].append((r,expected[0],expected[4]))
for (p,n),rows in groups.items():
    for r,risk,power in rows:
        dominated=any(x<=risk and y>=power and (x<risk or y>power) for _,x,y in rows)
        assert int(r['pareto'])==int(not dominated)
    point={}
    for fam in ('cusum','run'):
        out=[(r,risk,power) for r,risk,power in rows if r['family']==fam]
        selected=min((r for r,risk,_ in out if risk<=F(1,20)),key=lambda r: int(r['threshold']) if r['threshold']!='off' else 999)
        assert [r['threshold'] for r,_,_ in out if r['selected']=='1']==[selected['threshold']]
        point[fam]=F(selected['conditional'])
    wins['C' if point['cusum']>point['run'] else 'R' if point['cusum']<point['run'] else 'tie']+=1
    if (p,n) in [(F('.4'),12),(F('.9'),3)]:
        for fam,lo,hi in [('cusum','6','5'),('run','3','2')]:
            a,b=[next(r for r,_,_ in rows if r['family']==fam and r['threshold']==h) for h in (lo,hi)]
            w=(F('.05')-F(a['null_fa']))/(F(b['null_fa'])-F(a['null_fa']))
            mix=lambda k: (1-w)*F(a[k])+w*F(b[k])
            assert mix('null_fa')==F('.05')
            print(p,n,fam,'mixture power',float(mix('window')/mix('entered')))
print('verified rows',len(cases),'grid',len(groups),'rankings',dict(wins))
