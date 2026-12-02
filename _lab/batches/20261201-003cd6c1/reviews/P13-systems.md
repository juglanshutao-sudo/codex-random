# Causal Post independent V1 protocol and restart review

Reviewer `/root/review_systems`, 2026-12-02 UTC, CPython 3.12.14. I reviewed the engine, oracle, snapshot format, CLI, tests, README, examples and §5.1 of the cited CBCAST paper. The receiver passed an independently generated event-set comparison and fresh-process restart. A restart re-materializes every prior pending-buffer trace frame and discards it. This adds measurable transient memory to its documented history requirement.

## User workflow and sources

The following commands ran from `causal-post--003c--p13` with output in a scratch directory.

```sh
d=/tmp/r003-systems
mkdir -p "$d"
python3 -B -m unittest -v
python3 -B evidence/spike.py
python3 -B causal_post.py run examples/reunion.json > "$d/reunion.txt"
cmp examples/reunion.txt "$d/reunion.txt"
python3 -B causal_post.py run examples/reunion.json --until 10 --snapshot "$d/step10.json" --json > "$d/first.json"
cmp examples/step10.snapshot.json "$d/step10.json"
python3 -B causal_post.py resume "$d/step10.json" examples/after-step10.json --json > "$d/rest.json"
python3 -B causal_post.py run examples/reunion.json --json > "$d/whole.json"
python3 -B - <<'PY'
import json
from pathlib import Path
d=Path('/tmp/r003-systems')
a,b,c=[json.loads((d/name).read_text()) for name in ('first.json','rest.json','whole.json')]
assert a['trace']+b['trace']==c['trace'] and b['state']==c['state'] and b['oracle']==c['oracle']
print(c['oracle'])
PY
```

Eight tests passed. Full run and restart agreed on all 17 steps, 4 broadcasts, 12 deliveries, zero held, zero violations. Recomputed JSON digest after changing C's third clock count from 1 to true still produced exit 2, “checkpoint state differs from replay”. A two-step suffix healed A–C at step 11 and attempted unknown A:123 at step 12. It returned 2 and identified step 12. Reusing the step-10 checkpoint path as destination preserved every previous byte for both failed commands.

The CBCAST sender sequence check and all-other-components threshold are present in engine.py. The paper's assumed transport/group guarantees exceed the direct-link manual-retry model here. Cambridge 2024 Paper 5 Q5(b)(i) asks students to specify per-node state, broadcast and local delivery conditions under a reliable broadcast assumption. This supports the stated exercise design. Neither paper nor exam demonstrates learning outcomes for this tool. [Birman, Schiper and Stephenson, §5.1](https://cse.iitkgp.ac.in/~agupta/distsys/LogicalTime-BirmanSchieperStephenson.pdf) · [Cambridge Paper 5, printed p. 5](https://www.cl.cam.ac.uk/teaching/exams/pastpapers/y2024PAPER5.pdf#page=5)

```text
1a55eb8309a2ae6143a53c65a2721fb7fe0bffb2c58aaf70dfc0b7d778a19c1c  causal_post.py
4de3550d0211f84a6a249635ec84dddbe77f581b7d2028a79d1ecdd151ec485e  engine.py
b954cbf61d36095e58a3dff9b804e72c3191f82e4114a7428a3fff0d854802e5  oracle.py
d7408ac46cd30f23abc74390cbde19dea86ceab075bae352bc980f0fd596d8f2  scenario.py
9126d6abd757a03df689bea3708bbd30da2927a38b19d2034022f4eae80f4acb  step10.json
aaeff316ad08760ad9a887b635f9b5530a7a26cb99ab30bffc2414fcf1062cc3  reunion.txt
3296c9a51ff2763db1c0dd46947e9c59fa974be705e0777be1fee74916b188ca  whole.json
aaac290d3ba2261a22dedf85ec8ba7e393bf972c3e6141eaf92aa526b0008749  primary CBCAST PDF
3a8e058899ae2e042bcbf7076dcd03ab6557fb57a00279582958d2418a140ce1  Cambridge PDF
```

## Reverse-chain checkpoint cost

I restored a valid snapshot after A published N messages and B received N, …, 2. The missing A:1 prevented the waiting queue from draining. Tracemalloc measured restore alone, after construction and snapshotting. No suffix, trace rendering or audit was requested during measurement. Values are local observations.

| Broadcasts | Waiting at B | Peak Python allocations (MiB) | Elapsed seconds |
|---:|---:|---:|---:|
| 100 | 99 | 2.36 | 0.032 |
| 200 | 199 | 8.99 | 0.117 |
| 400 | 399 | 36.56 | 0.590 |

`restore` uses `load_scenario`, which creates a list of every historical frame. Each arrival frame contains all pending messages. Replay needs the resulting state and history. A replay path that suppresses historical frames can avoid keeping the quadratic intermediate data while retaining digest and state-continuity checks. The issue applies specifically to resume before its report runs, independent of the separately documented oracle and user-requested full-trace costs. Suggested V2 acceptance is state/trace equality for normal run and resume, plus a new reverse-chain peak measurement.

Run this script in the project directory.

```python
from pathlib import Path
import sys, tracemalloc, time
sys.path.insert(0,str(Path.cwd()))
from scenario import Lab, restore, snapshot, report
for k in [100,200,400]:
    lab=Lab(['A','B'])
    for i in range(k): lab.apply({'op':'post','at':'A','text':'p'})
    for i in range(k,1,-1): lab.apply({'op':'arrive','at':'B','id':f'A:{i}'})
    data=snapshot(lab)
    tracemalloc.start();t=time.perf_counter()
    resumed=restore(data)
    elapsed=time.perf_counter()-t
    _,p=tracemalloc.get_traced_memory();tracemalloc.stop()
    print(k,'messages',len(resumed.net.nodes['B'].held),'held',round(p/(1024**2),2),'MiB peak',round(elapsed,3),'s',flush=True)
```

## Independent event-set comparison

The script below uses only standard-library modules. Expected eligibility comes from the set of messages seen by the publisher before creating each message. It exercises four-node partitions, retries, relays of causality through application posts, independently shuffled final deliveries, and random restart points. The simulator is always invoked as a separate process. Sixteen seeds generated 2,164 operations. All observed statuses, releases and final orders matched. The counts were 290 posts, 654 already-delivered retries, 451 buffered, 55 already-buffered retries, 419 deliveries, 181 link-down statuses and 114 link-up statuses. These finite schedules complement the documented fixed-membership protocol argument.

```python
from pathlib import Path
import json, random, subprocess, sys
from collections import Counter
out=Path('/tmp/r003-systems')
ids=['A','B','C','D']; total=Counter()
def cli(*args):
    return json.loads(subprocess.check_output([sys.executable,'-B','causal_post.py',*args,'--json']))
for seed in range(16):
    rnd=random.Random(seed)
    posts={}; known={n:[] for n in ids}; held={n:[] for n in ids}; down=set(); steps=[]; observations=[]
    def apply(op):
        n=op.get('at'); released=[]; status=op['op']; pair=tuple(sorted([op.get('a',''),op.get('b','')]))
        if status in ('cut','heal'):
            if status=='cut': down.add(pair)
            else: down.discard(pair)
            status='link-down' if status=='cut' else 'link-up'
        elif status=='post':
            mid=n+':'+str(1+sum(m.startswith(n+':') for m in posts))
            posts[mid]=set(known[n]); known[n].append(mid); released=[mid]; status='posted'
        else:
            mid=op['id']; origin=mid.split(':')[0]
            if tuple(sorted((n,origin))) in down: status='link-down'
            elif mid in known[n]: status='duplicate-delivered'
            elif mid in held[n]: status='duplicate-buffered'
            else:
                held[n].append(mid)
                while (nextmid:=next((x for x in held[n] if posts[x] <= set(known[n])),None)):
                    known[n].append(nextmid); released.append(nextmid); held[n].remove(nextmid)
                status='delivered' if released else 'buffered'
        steps.append(op); observations.append((status,released)); total[status]+=1
    for i in range(60):
        n=rnd.choice(ids); z=rnd.random()
        if z<.30 or not posts: apply({'op':'post','at':n,'text':'生日'+str(i)})
        elif z<.85: apply({'op':'arrive','id':rnd.choice(list(posts)),'at':n})
        else:
            a,b=rnd.sample(ids,2); apply({'op':rnd.choice(['cut','heal']),'a':a,'b':b})
    for a,b in sorted(down): apply({'op':'heal','a':a,'b':b})
    for n in ids:
        order=list(posts); rnd.shuffle(order)
        for mid in order: apply({'op':'arrive','at':n,'id':mid})
    doc={'nodes':ids,'steps':steps}; path=out/'rand.json';path.write_text(json.dumps(doc))
    full=cli('run',path)
    assert [(f['status'],f.get('delivered',[])) for f in full['trace']]==observations
    assert all(full['state']['nodes'][n]['log']==known[n] and not held[n] for n in ids)
    cut=rnd.randrange(0,60); ck=out/'rand-snap.json';suffix=out/'rand-suffix.json'
    suffix.write_text(json.dumps({'steps':steps[cut:]}))
    first=cli('run',path,'--until',str(cut),'--snapshot',ck); nxt=cli('resume',ck,suffix)
    assert first['trace']+nxt['trace']==full['trace'] and nxt['state']==full['state'] and nxt['oracle']['ok']
print('16 seeded four-node scripts','total steps',sum(total.values()),'class totals',dict(total))
```
