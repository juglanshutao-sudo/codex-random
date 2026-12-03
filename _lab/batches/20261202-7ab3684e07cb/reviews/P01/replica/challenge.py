"""Run from the project's root: python3 -B /path/to/challenge.py"""
import csv
import itertools
import sys
from functools import reduce
from operator import xor
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from loom import replay

def order(g, k, layout):
    ids = list(range(g*k))
    if layout == "contiguous":
        return ids
    if layout == "round_robin":
        return sorted(ids, key=lambda i: (i%k, i//k))
    return sorted(ids, key=lambda i: (i%k, (i//k-i%k)%g))

def unknown_count(g, k, layout, mask):
    ids = order(g,k,layout)
    groups = [[t for t,v in enumerate(ids) if v//k == group] for group in range(g)]
    missing = [len(set(slots) & mask) for slots in groups]
    return sum(v for group,v in enumerate(missing) if v > 1 or (g*k+group) in mask)

count=0
with open('evidence/sweep.csv') as f:
    for row in csv.DictReader(f):
        g,k,w,d = (int(row[key]) for key in ('groups','depth','width','distance'))
        limit = g*k + (g if row['scope']=='frame' else 0)
        values = [unknown_count(g,k,row['layout'],set(range(s,s+w))|set(range(s+d,s+d+w)))
                  for s in range(limit-d-w+1)]
        assert (len(values),sum(v>0 for v in values),sum(values),max(values))==tuple(
            int(row[key]) for key in ('starts','failed','unknown_sum','unknown_max'))
        count+=len(values)
print('Rebuilt complete sweep via independent group assignments:',count,'observations')

g,k=2,3
inputs=list(itertools.product((0,1),repeat=g*k))
source=inputs[29]
masks=0
for bits in itertools.product((0,1),repeat=g*(k+1)):
    mask=[i for i,b in enumerate(bits) if b]
    observed=replay({'groups':g,'depth':k,'source_hex':bytes(source).hex(),'erased_slots':mask})
    for name,layout in observed['layouts'].items():
        ids=order(g,k,name)
        def signature(xs):
            word = [xs[i] for i in ids]+[reduce(xor,xs[i*k:(i+1)*k]) for i in range(g)]
            return tuple(x for t,x in enumerate(word) if not bits[t])
        matches=[xs for xs in inputs if signature(xs)==signature(source)]
        truth=[i for i in range(g*k) if len({xs[i] for xs in matches})>1]
        assert layout['unknown_source_ids']==truth
        assert layout['decoded_source_bytes']==[None if i in truth else x for i,x in enumerate(source)]
        masks+=1
print('Brute-force 64 possible source messages per physical mask/layout:',masks,'recoverability vectors match')

for g,k,mask,expected in [(3,3,[0,1,2,3,4],4),(3,3,[0,9],1),(1,1,[0,1],1)]:
    res=replay({'groups':g,'depth':k,'source_hex':'55'*(g*k),'erased_slots':mask})
    got=res['layouts']['round_robin']['unknown_source_ids']
    print('g,k,mask,unknown IDs:',g,k,mask,got)
    assert len(got)==expected
