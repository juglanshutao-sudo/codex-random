"""Cross-check frozen CSVs; use a fresh independent membership oracle over mutable layout."""
import csv
from collections import defaultdict,Counter
from hashlib import blake2b
from math import ceil, log
from pathlib import Path
import random
from statistics import mean
import sys

root=Path(sys.argv[1])
sys.path.insert(0,str(root))
from engine import Store

def read(name):
    with (root/'results'/name).open() as f: return list(csv.DictReader(f))
grid={(r['family'],r['seed'],r['policy']):r for r in read('grid.csv')}
ablation=read('ablation.csv')
for row in ablation:
    prior,later=(float(grid[row['family'],row['seed'],row[m]][row['metric']]) for m in ('before','after'))
    assert abs(float(row['delta'])-(later/prior-1))<1e-12
print('checked ablation rows',len(ablation))
bloom=read('bloom.csv')
grouped=defaultdict(dict)
for r in bloom:grouped[r['family'],r['seed'],r['policy']][int(r['bits_per_key'])]=r
for (family,seed,policy),budgets in grouped.items():
    for field in ('trace_sha256','hits','misses','wa','final_sha256','online_read','online_write','drain_read','drain_write','canonical_read','canonical_write'):
        assert len({r[field] for r in budgets.values()})==1
for budget in (0,4,10):
    diffs=[int(grouped['drift',str(s),'heat'][budget]['miss_p95'])-int(grouped['drift',str(s),'overlap'][budget]['miss_p95']) for s in range(100,106)]
    print('bits',budget,'drift seed p95 differences',diffs,'mean',mean(diffs))
    if budget:
        counts=Counter()
        for r in bloom:
            if int(r['bits_per_key'])==budget:
                for field in ('checks','negatives','false_positives','true_positives'):
                    counts[field]+=int(r['bloom_'+field])
        assert counts['checks']==counts['negatives']+counts['false_positives']+counts['true_positives']
        print('aggregate',counts,'FPR',counts['false_positives']/(counts['negatives']+counts['false_positives']))

# Build independent sets of bit positions from each observed file's physical keys
# (including tombstones); count probes by scanning every level and range directly.
def positions(key,size,count):
    h=blake2b(key.to_bytes(4,'big'),digest_size=16).digest()
    first=int.from_bytes(h[:8],'big')
    jump=int.from_bytes(h[8:],'big')|1
    return {(first+j*jump)%size for j in range(count)}

rng=random.Random(80916)
keys=[0,2**32-1]+list(range(100,118))+[i*901 for i in range(10)]
events=[(rng.choices(('put','del','get'),(3,4,6))[0],rng.choice(keys)) for _ in range(2000)]
queries=0
for bits in (1,4,10,32):
    for policy in ('roundrobin','overlap','cold','heat'):
        store=Store(rows=4,policy=policy,bloom_bits=bits)
        visible={}
        ref_bits={}
        for i,(op,k) in enumerate(events,1):
            if op=='get':
                real,probes=store.lookup(k)
                expected=visible.get(k)
                assert (real if real and real[1] is not None else None)==expected
                predicted=0
                if k not in store.mem:
                    for runs in store.levels:
                        for run in runs:
                            if not run.lo<=k<=run.hi:continue
                            size=8*ceil(len(run.data)*bits/8)
                            count=max(1,round(bits*log(2)))
                            if run.ident not in ref_bits:
                                ref_bits[run.ident]=set().union(*(positions(x,size,count) for x in run.data))
                            passes=positions(k,size,count)<=ref_bits[run.ident]
                            assert passes or k not in run.data
                            predicted+=passes
                assert predicted==probes
                store.window.append(None if expected else k)
                queries+=1
            else:
                record=i if op=='put' else None
                store.write(k,i,record)
                if record is None:visible.pop(k,None)
                else:visible[k]=(i,record)
            if i%128==0:store.tick(3500)
        store.drain()
        final={k:v for run in store.levels[2] for k,v in run.data.items()}
        assert final==visible
print('independently predicted exact probe and visible result for GETs',queries,'in 16 histories with tombstones at bits=1,4,10,32')
