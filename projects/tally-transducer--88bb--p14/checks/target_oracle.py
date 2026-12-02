"""Independent P13 review oracle, seed 20261202. Enumerates all accepted DAG paths."""
from collections import Counter
from random import Random
from pathlib import Path
from decimal import Decimal
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tally import decode
rng=Random(20261202)
counts=Counter()
for _ in range(120):
    arcs=[]
    for i in range(3):
        for j in range(i+1,4):
            for k in range(rng.randint(1,3)):
                arcs.append(dict(id=f'{i}>{j}#{k}',src=str(i),dst=str(j),read=rng.choice(['','a','b','ab']),write=rng.choice(['','x','xy','y']),cost=rng.choice(['0','0.1','0.2'])))
    final={'3':'0.1','2':'0.2'}
    model=dict(start='0',arcs=arcs,final=final)
    visits=[]
    def visit(st,seq,txt,cost,ids):
        if st in final:
            visits.append((seq,txt,cost+Decimal(final[st]),ids))
        for a in arcs:
            if a['src']==st:
                visit(a['dst'], seq+a['read'],txt+a['write'],cost+Decimal(a['cost']),ids+[a['id']])
    visit('0','','',Decimal(0),[])
    for seq in ['','a','b','ab']:
        rows=[row for row in visits if row[0]==seq]
        for tgt in ['','x','xy','y','?']:
            r=decode(model,seq,target=tgt)
            best=min((row[2] for row in rows),default=None)
            assert (Decimal(r['unconstrained_cost']) if r['unconstrained_cost'] is not None else None)==best
            valid=[v for v in rows if v[1]==tgt]
            if not valid:
                assert r['status']=='no_match' and r['extra_cost'] is None
                counts['no match']+=1
                continue
            opt=min(a[2] for a in valid)
            ids=[p[3] for p in valid if p[2]==opt]
            assert Decimal(r['cost'])==opt and Decimal(r['extra_cost'])==opt-best
            assert r['paths']==('one' if len(ids)==1 else 'multiple') and r['outputs']=='one'
            for name in ['best','alternative']:
                if r.get(name):
                    assert [s['id'] for s in r[name]['steps']] in ids and r[name]['output']==tgt
            counts[r['paths']]+=1
print(counts)
