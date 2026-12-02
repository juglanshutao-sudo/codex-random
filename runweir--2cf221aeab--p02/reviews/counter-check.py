import bisect,csv,hashlib,math,random,sys
from collections import Counter
from pathlib import Path
root=Path(sys.argv[1]); rows=list(csv.DictReader((root/'evidence/study/trials.csv').open()))
checks=Counter()
for workload in ('shift','busy','calm','spikes','ties'):
    for seed in range(10):
        rng=random.Random(seed); events=[]
        for i in range(1200):
            t=(i//12)*12 if workload=='ties' else i
            if workload=='spikes' and i%96==0:d=120
            else:
                bound={'shift':(4,48,4)[i//400],'busy':48,'calm':4,'spikes':4,'ties':15}[workload]
                d=rng.randint(0,bound)
            events.append((t+d,i,t))
        events.sort()
        digest=hashlib.sha256(''.join(f'{t},{a},{i}\n' for a,i,t in events).encode()).hexdigest()
        arrivals=[a for a,_,_ in events]
        for policy in ('fixed8','fixed32','adaptive'):
            high=None; front=[]; out_of_order=[]; accepted=[]; depth=[]
            for a,i,t in events:
                high=t if high is None else max(high,t)
                out_of_order.append(high-t)
                window=out_of_order[-64:]
                lag=sorted(window)[math.ceil(len(window)*.95)-1] if policy=='adaptive' else int(policy[5:])
                accepted.append(not front or t>=front[-1])
                front.append(max(front[-1],high-lag) if front else high-lag)
            release=[bisect.bisect_right(front,t,lo=j) if accepted[j] else None for j,(_,_,t) in enumerate(events)]
            released=Counter(r for r in release if r is not None)
            resident=0
            for j,keep in enumerate(accepted):
                resident+=int(keep);depth.append(resident);resident-=released[j]
            for r in rows:
                if (r['workload'],int(r['seed']),r['policy'])!=(workload,seed,policy):continue
                cohort=r['cohort'];start=0 if cohort=='all' else bisect.bisect_left(arrivals,int(cohort[5:]))
                js=range(start,1200 if cohort=='all' else start+64)
                waits=sorted(arrivals[min(release[j],1199)]-arrivals[j] for j in js if accepted[j])
                vals=(len(js),len(js)-len(waits),len(waits),max(depth[j] for j in js),sum(release[j]==1200 for j in js),waits[math.ceil(.95*len(waits))-1])
                assert tuple(int(r[k]) for k in ('events','late','published','peak','eof','wait_p95'))==vals
                assert digest==r['trace_sha256'];checks[cohort]+=1
print('verified rows by cohort',dict(checks))
