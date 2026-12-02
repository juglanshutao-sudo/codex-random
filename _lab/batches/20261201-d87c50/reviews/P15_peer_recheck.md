# P15 independent post-fix recheck

Reviewed 2026-12-01 UTC by /root/p12. The batch lead confirmed freeze at 2e292c587945a44b86ddf909e4ec2ab5c99ce4d5. CPython 3.12.14. The separate black-box harness calls the public JSON stdin CLI for every case.

**Original defect resolved.** The same two-program withdrawal and restoration from the V1 peer report yields two matching serial orders. The down→up commit sums are 0,1 and the up→down commit sums are 2,1. Both end with their separately labeled final invariant true. The first serial order now identifies the transient violation at the responsible commit.

**New version-order diagnostics checked.** I generated 72 deterministic four-program schedules. Each uses three fixed instructions and point keys chosen among x,y,z, including repeated values, reads of pending writes, overlapping writes, explicit aborts and transaction conflicts. My independent direct-store enumerator tests each permutation of the actual committed programs. For every key it retains the serial sequence of writer identities. For each read it compares the key, source class and exact writer. This oracle does not use or construct dependency edges. Its accepted orders matched the CLI’s complete compatible-order list in all 72 cases. Fourteen schedules had a cycle and zero compatible orders. Every emitted cycle formed a closed chain of edges. A total of 135 aborted programs were excluded across the schedules.

The source suite passed 18/18. The supplied `python -B verify_orders.py` completed successfully. These checks cover in-memory point-key programs in the documented model. Original issue closed, and no remaining blocker was observed.

<details><summary>Independent reproduction script</summary>

Save as check.py and run `python -B check.py /path/to/version-weir`.

```python
from collections import defaultdict
import itertools,json,random,subprocess,sys
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve()
def run(c):
    proc=subprocess.run([sys.executable,'-B','replay.py','--json','-'],cwd=ROOT,input=json.dumps(c).encode(),capture_output=True,check=True)
    return json.loads(proc.stdout)
def full(programs,names=None):
    return [[n,a] for n in names or programs for a in ['begin']+['next']*len(programs[n])+['commit']]
prog={'down':[{'write':'x','value':0}],'up':[{'write':'y','value':1}]}
rule={'sum':['x','y'],'at_least':1}
r=run({'initial':{'x':1,'y':0},'transactions':prog,'schedule':full(prog,['up','down']),'invariant':rule})
assert len(r['matching_serial_orders'])==2
for row in r['serial']:
    sums=[z['invariant']['sum'] for z in row['commits']]
    print('transient',row['order'],sums,row['final_invariant']['holds'])
    assert sums==([0,1] if row['order'][0]=='down' else [2,1])
# Independent source-identity oracle. Reconstruct candidate serial histories
# with explicit version authors, checking the observed read origin and version chain.
def compatible(initial,progs,schedule_run):
    committed=[t for t,v in schedule_run['status'].items() if v=='committed']
    chains={k:[v['writer'] for v in vs] for k,vs in schedule_run['versions'].items()}
    reads=defaultdict(list)
    for e in schedule_run['trace']:
        if e['tx'] in committed and 'read' in e: reads[e['tx']].append((e['read'],e['source'],e['writer']))
    ok=[]
    for order in itertools.permutations(sorted(committed)):
        hist={k:[None] for k in initial}
        obs=defaultdict(list)
        for t in order:
            buffer=set()
            for op in progs[t]:
                if 'read' in op:
                    k=op['read']
                    obs[t].append((k,'own_buffer',t) if k in buffer else (k,'committed',hist[k][-1]))
                else: buffer.add(op['write'])
            for k in buffer: hist[k].append(t)
        if hist==chains and reads==obs: ok.append(list(order))
    return ok
rng=random.Random(20261201); checked=0; cycles=0; projected=0
for i in range(72):
    keys=list('xyz'); initial=dict.fromkeys(keys,1)
    names=list('ABCD'); progs={}
    for t in names:
        progs[t]=[{'read':rng.choice(keys),'as':'r'} if rng.random()<.50 else {'write':rng.choice(keys),'value':rng.choice((1,2))} for _ in range(3)]
    actions={t:['begin']+['next']*3+['abort' if i%8==0 and t=='D' else 'commit'] for t in names}
    actions_draw=[]
    while actions:
        t=rng.choice(list(actions));actions_draw.append([t,actions[t].pop(0)])
        if not actions[t]: del actions[t]
    c={'initial':initial,'transactions':progs,'schedule':actions_draw,'invariant':{'sum':keys,'at_least':1}}
    r=run(c)
    dep=next(v for v in r.values() if isinstance(v,dict) and 'compatible_serial_orders' in v)
    expected=compatible(initial,progs,r)
    assert expected==dep['compatible_serial_orders'],(i,expected,dep)
    assert bool(dep['cycle'])==bool(not expected)
    for e,f in zip(dep['cycle'],dep['cycle'][1:]+dep['cycle'][:1]): assert e['after']==f['before']
    projected+=sum(s=='aborted' for s in r['status'].values()); cycles+=bool(dep['cycle']);checked+=1
print('source/version identity oracle',checked,'random four-program schedules;',cycles,'cyclic;',projected,'aborted transactions projected out')
```

</details>
