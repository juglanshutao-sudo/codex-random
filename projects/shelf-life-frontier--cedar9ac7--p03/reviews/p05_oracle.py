import itertools,random,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shelf import solve

def oracle(sc):
    units=[lot for lot in sc['lots'] for _ in range(lot['qty'])]
    states={(0,0)}
    for o in sc['orders']:
        nex=set(states)
        for mask,k in states:
            eligible=[i for i,u in enumerate(units) if not (1<<i)&mask and u['arrival']<=o['day']<u['expiry'] and o['day']+o['life']<=u['expiry']]
            for sel in itertools.combinations(eligible,o['qty']):
                nex.add((mask|sum(1<<i for i in sel),k+1))
        states=nex
    pts={(len(sc['orders'])-k,len(units)-mask.bit_count()) for mask,k in states}
    return {p for p in pts if all(q==p or q[0]>p[0] or q[1]>p[1] for q in pts)}

for seed in range(700):
    r=random.Random(812713+seed)
    lots=[]
    for i in range(r.randint(0,4)):
        a=r.randrange(5);lots.append(dict(id=str(i),arrival=a,expiry=a+r.randint(1,3),qty=r.randint(1,2)))
    orders=[dict(id=str(i),day=d,qty=r.randint(1,4),life=r.randint(0,4)) for i,d in enumerate(sorted(r.choices(range(6),k=r.randint(0,7))))]
    sc=dict(lots=lots,orders=orders)
    actual={(p['missed_orders'],p['expired_units']) for p in solve(sc)['frontier']}
    assert actual==oracle(sc),seed
print('700 unit-labelled subset oracles matched')
