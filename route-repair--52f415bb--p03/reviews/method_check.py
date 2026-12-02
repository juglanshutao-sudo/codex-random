"""Independent persistent integer edge oracle and frozen aggregation. Run from project."""
import csv
import json
import random
import statistics
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

def oracle(n,edges,start,goal):
    d=[None]*n; d[start]=0
    for _ in range(n-1):
        changed=False
        for (a,b),w in edges.items():
            for i,j in ((a,b),(b,a)):
                if d[i] is not None and (d[j] is None or d[i]+w<d[j]):
                    d[j]=d[i]+w;changed=True
        if not changed: break
    return d[goal]

def main():
    edges=[(i,j) for i in range(35) for j in (i+1,i+7)
           if j<35 and (j==i+7 or i//7==j//7)]
    with TemporaryDirectory() as tmp:
        counts=[0,0];p=Path(tmp)/'trace.json'
        for seed in range(8):
            rng=random.Random(44000+seed);start,goal=rng.sample(range(35),2)
            ed={pair:rng.randint(1,9) for pair in rng.sample(edges,40)}
            spec=dict(width=7,height=5,start=start,goal=goal,edges=[[*k,v] for k,v in ed.items()],events=[])
            states=[ed.copy()]
            for t in range(70):
                updates=[]
                for pair in rng.sample(edges,rng.randint(1,8)):
                    w=rng.choice([None,None,1,2,5,9,16])
                    updates.append([*pair,w])
                    if w is None: ed.pop(pair,None)
                    else: ed[pair]=w
                spec['events'].append({'name':str(t),'set':updates})
                states.append(ed.copy())
            p.write_text(json.dumps(spec))
            proc=subprocess.run([sys.executable,'-B','study.py','replay',str(p)],capture_output=True,text=True,check=True)
            rows=[json.loads(x) for x in proc.stdout.splitlines()]
            assert len(rows)==len(states)
            for row,state in zip(rows,states):
                cost=oracle(35,state,start,goal)
                assert row['cost']==cost
                if cost is None: assert not row['path']
                else:
                    walk=row['path']; assert walk[0]==start and walk[-1]==goal and len(set(walk))==len(walk)
                    assert sum(state[tuple(sorted(e))] for e in zip(walk,walk[1:]))==cost
                counts[int(cost is None)]+=1
        print('fresh cumulative asymmetric maps: reachable,unreachable=',counts)
    rows=list(csv.DictReader(open('evidence/steps.csv')))
    seedrows=list(csv.DictReader(open('evidence/seeds.csv')))
    per={}
    for s in seedrows:
        group=[r for r in rows if r['condition']==s['condition'] and r['seed']==s['seed']]
        for nm,g in [('edited',group[1:]),('including_initial',group)]:
            for a in ['lpa','astar','large_g','zero_h_lpa']:
                for m in ['valid','stale','ns']:
                    k=a+'_'+m
                    assert int(s[nm+'_'+k])==sum(int(r[k]) for r in g)
        per.setdefault(s['condition'],[]).append(int(s['edited_lpa_valid'])/int(s['edited_astar_valid']))
    print('step rows=',len(rows),'paired seeds=',len(seedrows),'median=',{k:statistics.median(v) for k,v in per.items()})
if __name__=='__main__': main()
