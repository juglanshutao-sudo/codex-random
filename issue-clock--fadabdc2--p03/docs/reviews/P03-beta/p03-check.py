import csv,itertools,json,sys,hashlib,collections
from pathlib import Path
project=Path(sys.argv[1])
e=project/'evidence'
graphs={v['id']:v for line in (e/'graphs.jsonl').read_text().splitlines() if (v:=json.loads(line))}
refs={(v['id'],v['model']):v for line in (e/'frontiers.jsonl').read_text().splitlines() if (v:=json.loads(line))}
measures=list(csv.DictReader((e/'measurements.csv').open()))
pairs=list(csv.DictReader((e/'paired.csv').open()))
rows={(v['graph'],v['model'],v['budget'],v['policy']):v for v in measures}
expected=set(itertools.product(graphs,['unit','mixed'],['2','4'],['source','ready','critical','pressure']))
assert set(rows)==expected and len(measures)==len(expected)
hits=[]
for r in pairs:
    key=(r['graph'],r['model'],r['budget'])
    a,b=rows[key+('critical',)],rows[key+('pressure',)]
    dc=int(b['makespan'])-int(a['makespan']); dp=int(b['peak'])-int(a['peak'])
    assert (dc,dp)==(int(r['cycles_delta']),int(r['peak_delta']))
    if '.8.' in key[0] and key[1:]==('mixed','2') and dc>0 and dp<0: hits.append(key[0])
print('qualified:',','.join(hits),flush=True)
assert len(hits)==7
for name,v in graphs.items():
    g=v['nodes']
    assert hashlib.sha256(json.dumps(g,sort_keys=True,separators=(',',':')).encode()).hexdigest()==v['sha256']
    for m in ('unit','mixed'):
        for pol in ('source','ready','critical','pressure'):
            for budget in ['2','4']:
                row=rows[name,m,budget,pol]
                assert int(row['makespan'])==len(g)+int(row['internal_stalls'])+int(row['trailing_stalls'])
                assert int(row['excess'])==max(0,int(row['peak'])-int(budget))
                if m=='unit': assert int(row['makespan'])==len(g)
# Enumerate all permutations (including initially illegal ones) for every small graph.
# Do not import the project. Use predecessor-successor position intervals for pressure.
orders=0
for name,v in graphs.items():
    g=v['nodes']; n=len(g)
    if n!=8: continue
    byref={m:refs[name,m] for m in ('mixed','unit')}
    edges={(a,b) for b,node in enumerate(g) for a in node['args']}
    users=[[b for a,b in edges if a==i] for i in range(n)]
    costs=[4 if node['op']=='mul' else 1 for node in g]
    outcomes={m:set() for m in byref}; nlegal=0
    for p in itertools.permutations(range(n)):
        pos=[0]*n
        for t,v in enumerate(p): pos[v]=t
        if any(pos[a]>=pos[b] for a,b in edges): continue
        nlegal+=1; clock=0; finish={}
        live=[0]*n
        for node in p:
            if users[node]:
                for t in range(pos[node],max(pos[u] for u in users[node])): live[t]+=1
            t=max([clock]+[finish[a] for a in g[node]['args']])
            finish[node]=t+costs[node]
            clock=t+1
        peak=max(live)
        outcomes['mixed'].add((max(finish.values()),peak))
        outcomes['unit'].add((n,peak))
    for m,s in outcomes.items():
        actual={p for p in s if all(q==p or q[0]>p[0] or q[1]>p[1] for q in s)}
        stored={(p['makespan'],p['peak']) for p in byref[m]['frontier']}
        assert actual==stored and byref[m]['orders']==nlegal,(name,m)
    orders+=nlegal
print('independent validation of all 180 digests, 2880 policy rows, 720 deltas, 180 frontiers,',orders,'legal orderings per model')
