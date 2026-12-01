"""Run against frozen run-heat with PYTHONPATH=. from the project directory."""
import csv
import random
from collections import Counter, defaultdict
from hashlib import sha256
from statistics import mean
import struct
from pathlib import Path
from replay import replay
from engine import POLICIES

runs=0
for seed in range(10):
    rng=random.Random(seed)
    ops=[]
    live={}
    true_misses=0
    for t in range(1,2001):
        key=rng.randrange(20)
        op=rng.choices(['PUT','DELETE','GET'],weights=[2,3,5])[0]
        value=rng.randrange(3) if op=='PUT' else None
        if op=='PUT':live[key]=(t,value)
        elif op=='DELETE':live.pop(key,None)
        elif key not in live:true_misses+=1
        ops.append((op,key,value))
    digest=sha256(b''.join(struct.pack('>IQI',k,*value) for k,value in sorted(live.items()))).hexdigest()
    for policy in POLICIES:
        for rows,grant in ((2,0),(3,151),(9,100000)):
            audit=[]
            result=replay(ops,policy,rows=rows,grant=grant,log=audit.append)
            assert result['final_sha256']==digest and result['misses']==true_misses
            assert sum(e['input_bytes'] for e in audit if e['kind']=='pick')==result['online_read']
            assert sum(e['input_bytes'] for e in audit if e['kind']=='merge' and e['phase']=='drain')==result['drain_read']
            runs+=1
print('independent random histories, grants and caps matched',runs)
by=defaultdict(dict)
with open('results/grid.csv') as f:
    for r in csv.DictReader(f):
        if r['family']=='drift':by[int(r['seed'])][r['policy']]=r
for comparator in ('overlap','cold'):
    for metric in ('wa','miss_p95'):
        a=[float(v['heat'][metric])/float(v[comparator][metric])-1 for v in by.values()]
        print('heat vs',comparator,metric,round(100*mean(a),4),'%',sum(x<0 for x in a),'strict wins /',len(a))
