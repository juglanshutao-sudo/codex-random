import csv, itertools, random
from collections import defaultdict,Counter
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
from disk import simulate

def independent(trace, policy, transfer):
    todo = set(range(len(trace)))
    clock, head, sign, batch = 0, 32, 1, 0
    group = set()
    timeline = []
    while todo:
        clock = max(clock, min(trace[i][0] for i in todo))
        arrived = {i for i in todo if trace[i][0] <= clock}
        if policy=='frozen':
            if not group:
                group, batch = arrived, batch+1
            candidates = group
        else:
            candidates = arrived
        if policy=='fcfs':
            i = min(candidates, key=lambda i: (trace[i][0],i))
        else:
            tracks = sorted({trace[i][1] for i in candidates})
            same_or_forward = [t for t in tracks if sign*(t-head)>=0]
            if not same_or_forward:
                sign = -sign
                same_or_forward = tracks
            target = min(same_or_forward) if sign > 0 else max(same_or_forward)
            i = min((i for i in candidates if trace[i][1]==target), key=lambda i: (trace[i][0],i))
        at,track = trace[i]
        dist = abs(track-head)
        finish = clock+dist+transfer
        timeline.append((i,at,track,clock,finish,dist,clock-at,batch))
        group.discard(i)
        todo.discard(i)
        head, clock = track, finish
    return timeline

trace_by_key=defaultdict(list)
for row in csv.DictReader(open('results/inputs.csv')):
    trace_by_key[row['kind'],int(row['seed'])].append((int(row['arrival']),int(row['track'])))
checks=0
for row in csv.DictReader(open('results/samples.csv')):
    key = row['kind'], int(row['seed'])
    ref = independent(trace_by_key[key], row['policy'], int(row['transfer']))
    assert (sum(e[5] for e in ref),max(e[6] for e in ref),ref[-1][4]) == tuple(int(row[k]) for k in ('seek','max_wait','finish'))
    if key[0]=='hot':
        assert next(e[6] for e in ref if e[0]==1)==int(row['tagged_wait'])
    checks += 1
print('independent metric matches:',checks)
rng=random.Random(933)
for k in range(500):
    trace = [(rng.choice([0,1,2,4,5,7,20]),rng.choice([0,31,32,33,63])) for i in range(rng.randrange(0,17))]
    for p, t in itertools.product(('fcfs','look','frozen'),(1,2,4)):
        production = [tuple(vars(event).values()) for event in simulate(trace,p,t)]
        assert production == independent(trace,p,t), (k,p,t)
print('all-field independent event checks: 4500/4500 traces/policies/costs')
for n in (12,24,48,96):
    changes=[]
    for sd in range(32):
        trace=trace_by_key['hot',sd][:n]
        look=max(e[6] for e in independent(trace,'look',2))
        frozen=max(e[6] for e in independent(trace,'frozen',2))
        changes.append(frozen-look)
    print('hot prefix',n,tuple(sum(c(v) for v in changes) for c in (lambda v:v<0,lambda v:v==0,lambda v:v>0)))
