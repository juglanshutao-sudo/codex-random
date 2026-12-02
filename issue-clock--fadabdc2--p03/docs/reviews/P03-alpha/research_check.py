import csv, hashlib, itertools, json, sys
from collections import Counter
from pathlib import Path
root=Path(sys.argv[1])/'evidence'
graphs=[json.loads(r) for r in open(root/'graphs.jsonl')]
refs={(r['id'],r['model']):r for r in map(json.loads,open(root/'frontiers.jsonl'))}
meas={(r['graph'],r['model'],int(r['budget']),r['policy']):r for r in csv.DictReader(open(root/'measurements.csv'))}
perms=list(itertools.permutations(range(8)))
orders=[(order,[order.index(i) for i in range(8)]) for order in perms]
primary=Counter(); verifies=0; scored=0; comps=0
for item in graphs:
    name,graph=item['id'],item['nodes']
    assert hashlib.sha256(json.dumps(graph,sort_keys=True,separators=(',',':')).encode()).hexdigest()==item['sha256']
    n=len(graph); deps=[set(k['args']) for k in graph]
    child=[set(i for i in range(n) if v in deps[i]) for v in range(n)]
    edges=[(j,i) for i in range(n) for j in deps[i]]
    valid=[order for order,where in orders if all(where[a]<where[b] for a,b in edges)] if n==8 else None
    def pressure(done): return sum(bool(child[j]-done) for j in done)
    for model in ('mixed','unit'):
        delay=[4 if model=='mixed' and k['op']=='mul' else 1 for k in graph]
        if n==8:
            outcomes=set()
            for order in valid:
                ends={}; t=0; peak=0
                for v in order:
                    t=max([t]+[ends[j] for j in deps[v]])
                    ends[v]=t+delay[v]; t+=1; peak=max(peak,pressure(ends.keys()))
                outcomes.add((max(ends.values()),peak))
            efficient=sorted(pt for pt in outcomes if not any(other!=pt and all(a<=b for a,b in zip(other,pt)) for other in outcomes))
            reference=refs[name,model]
            assert len(valid)==reference['orders']
            assert efficient==[(p['makespan'],p['peak']) for p in reference['frontier']]
            scored+=len(valid); verifies+=1
        tail=[0]*n
        for v in reversed(range(n)):
            tail[v]=delay[v]+max((tail[c] for c in child[v]),default=0)
        for b in [2,4]:
            observed={}
            for policy in ['source','ready','critical','pressure']:
                t=0; starts={}; finish={}; peak=0
                while len(starts)<n:
                    available=[i for i in range(n) if i not in starts]
                    if policy=='source': available=available[:1]
                    available=[i for i in available if all(j in finish and finish[j]<=t for j in deps[i])]
                    if not available: t+=1; continue
                    if policy=='pressure': v=min(available,key=lambda x:(max(0,pressure(set(starts)|{x})-b),-tail[x],x))
                    elif policy=='critical': v=min(available,key=lambda x:(-tail[x],x))
                    else: v=available[0]
                    starts[v]=t; finish[v]=t+delay[v]; peak=max(peak,pressure(starts.keys())); t+=1
                actual=[max(finish.values()),peak,max(0,peak-b),max(starts.values())+1-n,max(finish.values())-max(starts.values())-1]
                expected=meas[name,model,b,policy]
                assert actual==[int(expected[k]) for k in ['makespan','peak','excess','internal_stalls','trailing_stalls']]
                observed[policy]=tuple(actual[:2]); comps+=1
            if n==8 and model=='mixed' and b==2:
                p,c=observed['pressure'],observed['critical']
                sig=lambda x:(x>0)-(x<0)
                primary[sig(p[0]-c[0]),sig(p[1]-c[1])]+=1
                if p[0]>c[0] and p[1]<c[1]:
                    penalty=min(time for time,peak in efficient if peak<=p[1])-min(t for t,_ in efficient)
                    print(name, 'critical',c,'pressure',p,'frontier',efficient,'cycle loss above best at pressure target',p[0]-min(time for time,peak in efficient if peak<=p[1]),'necessary loss from global fastest',penalty)
print('verified frontiers',verifies,'orders',scored,'policy rows',comps,'primary cells',sorted(primary.items()))
