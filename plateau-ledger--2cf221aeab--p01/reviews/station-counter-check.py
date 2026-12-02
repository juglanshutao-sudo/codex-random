"""Independent max-min isotonic regression and station-level CLI reproduction."""
import csv
import itertools
import json
import random
import subprocess
import sys
import tempfile
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path

root = Path(sys.argv[1]).resolve()
tol = F(1,10**12)

@lru_cache(maxsize=8192)
def fit(ys, ws):
    # Slope of the greatest convex minorant at each point, expressed by interval means.
    p, q = [0], [0]
    for y,w in zip(ys,ws):
        p.append(p[-1]+y*w)
        q.append(q[-1]+w)
    def mean(i,j):
        return F(p[j]-p[i],q[j]-q[i])
    return tuple(max(min(mean(a,b) for b in range(k+1,len(ys)+1)) for a in range(k+1)) for k in range(len(ys)))

def deletion(ys,ws):
    full=fit(tuple(ys),tuple(ws))
    def refit(ids):
        return fit(tuple(ys[i] for i in ids),tuple(ws[i] for i in ids))
    rows=[]
    for d,value in enumerate(full):
        survivors=[i for i in range(len(ys)) if i!=d]
        lo=full.index(value); hi=len(ys)-1-full[::-1].index(value)
        inside=[i for i in survivors if lo<=i<=hi]
        before=[full[i] for i in survivors]; after=refit(survivors)
        local=dict(zip(survivors,before))
        for i,y in zip(inside,refit(inside)):
            if lo: y=max(y,full[lo-1])
            if hi+1<len(ys): y=min(y,full[hi+1])
            local[i]=y
        approx=[local[i] for i in survivors]
        changes=[b-a for a,b in zip(before,after)]
        moved=[i for i,c in zip(survivors,changes) if c]
        rows.append(dict(delete=d,original_pool=[lo,hi],survivor_indices=survivors,full_before=before,full_after=after,
                         local_after=approx,exact_score=max(map(abs,changes)),local_score=max(abs(b-a) for a,b in zip(before,approx)),
                         maximum_error=max(abs(a-b) for a,b in zip(after,approx)),outside=sum(i<lo or i>hi for i in moved),
                         radius=max((abs(i-d) for i in moved),default=0), changed=len(moved), signed=changes))
    return rows

def winners(rows,key):
    best=max(r[key] for r in rows)
    return [r['delete'] for r in rows if best-r[key]<=tol]

def verify_panel(panel):
    cases=csv.DictReader((panel/'cases.csv').open())
    ranks=csv.DictReader((panel/'rankings.csv').open())
    def vals(s):
        return tuple(map(F,s.split('|')))
    total=[]
    for ws in ((1,1,1,1,1),(1,3,2,4,1)):
        ns=dict(datasets=0,deletions=0,predictions=0,local_disagreements=0,outside_pool=0,stationary=0,maximum_radius=0,changed_winner_sets=0,maximum_error=0)
        for ys in itertools.product((-2,0,3),repeat=5):
            rows=deletion(ys,ws);r=next(ranks)
            assert (ws,ys)==(vals(r['weights']),vals(r['responses']))
            w1,w2=winners(rows,'exact_score'),winners(rows,'local_score')
            assert (tuple(w1),tuple(w2))==(vals(r['full_winners']),vals(r['local_winners']))
            ns['datasets']+=1;ns['changed_winner_sets']+=w1!=w2
            for v in rows:
                r=next(cases);assert (ws,ys)==(vals(r['weights']),vals(r['responses']))
                for key in ('delete','exact_score','local_score','maximum_error','outside','radius'):
                    assert v[key]==F(r[key]),(ws,ys,key,r,v)
                for key in ('original_pool','survivor_indices','full_before','full_after','local_after'):
                    assert tuple(v[key])==vals(r[key]),(ws,ys,key,r,v)
                ns['deletions']+=1;ns['predictions']+=len(v['survivor_indices'])
                ns['local_disagreements']+=v['maximum_error']>tol;ns['outside_pool']+=v['outside']>0
                ns['stationary']+=v['exact_score']==0;ns['maximum_radius']=max(ns['maximum_radius'],v['radius'])
                ns['maximum_error']=max(ns['maximum_error'],v['maximum_error'])
        reported=json.loads((panel/'summary.json').read_text())['by_weights']['|'.join(map(str,ws))]
        assert {k:F(v) for k,v in reported.items()}==ns
        print(ws, ns);total.append(ns)
    assert next(cases,None) is None and next(ranks,None) is None
    sm=json.loads((panel/'summary.json').read_text())
    assert not sm['H2_supported'] and F(sm['tolerance'])==tol
    assert {k:F(v) for k,v in sm['overall'].items()}=={k:(max if k.startswith('maximum') else sum)(z[k] for z in total) for k in total[0]}

def display(f):
    try:v=float(f)
    except OverflowError:return str(f)
    return v if v or not f else str(f)

def cli(work,groups,xs,focus=None):
    path=work/'user.csv'; items=[(x,y) for x,group in zip(xs,groups) for y in group]
    random.Random(345).shuffle(items)
    path.write_text('x,y\n'+''.join(f'{x},{y}\n' for x,y in items))
    args=[sys.executable,root/'ledger.py','influence',path]
    if focus is not None:args+=['--station',str(focus)]
    dto=json.loads(subprocess.check_output(args,text=True));ranks=dto['ranking']
    ws=[len(g) for g in groups]; ys=[sum(map(lambda y:F(float(y)),g))/len(g) for g in groups]
    rows=deletion(ys,ws);tops=winners(rows,'exact_score')
    order=sorted(range(len(xs)),key=lambda i:(-rows[i]['exact_score'],xs[i]))
    assert dto['station_count']==len(xs) and [r['deleted'] for r in ranks]==[xs[i] for i in order]
    for i,r in zip(order,ranks):
        a=rows[i]
        assert r['original_pool']==[xs[k] for k in a['original_pool']]
        assert r['removed_observations']==ws[i] and r['changed_survivors']==a['changed']
        assert r['maximum_within_tolerance']==(i in tops) and r['tied_maximum']==(i in tops and len(tops)>1)
        for key,expected in [('maximum_displacement','exact_score'),('local_maximum_displacement','local_score'),('local_maximum_error','maximum_error'),('outside_original_pool','outside'),('furthest_steps','radius')]:
            assert r[key]==display(a[expected]),(i,key,r,a)
        if focus is None or xs[i]==focus:
            ss=r['survivors'];assert [s['x'] for s in ss]==[xs[k] for k in a['survivor_indices']]
            for k,s in enumerate(ss):
                for label,arr in [('before','full_before'),('after','full_after'),('local','local_after'),('signed_change','signed')]:
                    assert s[label]==display(a[arr][k])
        else:assert 'survivors' not in r
    return ranks

with tempfile.TemporaryDirectory() as folder:
    work=Path(folder);panel=work/'panel'
    subprocess.run([sys.executable,root/'ledger.py','panel',panel],stdout=subprocess.DEVNULL,check=True)
    for name in ('cases.csv','rankings.csv','summary.json'):
        assert (panel/name).read_bytes()==(root/'evidence/influence'/name).read_bytes()
    verify_panel(panel)
    cases=[([[2],[10],[-2],[5]],[0,1,2,3]),([[1],[1]],[0,1]),([[1,2],[3]],[0,9]),
           ([[2],[-2],[-1]],[-3,1,2]),([[1e16,1,-1e16],[.125,-.25],[1,-3,.5]],[1,2,4]),
           ([[1.7976931348623157e308],[-1.7976931348623157e308]*3,[0]],[0,1,2]),
           ([[5e-324],[0,0,0],[0]],[0,10,11]),([[1e-13],[3e-13],[0],[2e-13]],[0,4,7,9])]
    for groups,xs in cases:
        cli(work,groups,xs)
        for focus in xs: cli(work,groups,xs,focus)
    rng=random.Random(1122)
    for _ in range(24):
        n=rng.randint(2,8);xs=sorted(rng.sample(range(-50,50),n))
        groups=[[rng.choice([-.3125,.125,3,-10,9e-14,.35,10]) for j in range(rng.randint(1,5))] for i in range(n)]
        cli(work,groups,xs,rng.choice(xs))
    for data,more in [('x,y\n0,2\n0,3\n',[]),('x,y\n0,3\ninf,4\n',[]),('x,y\n0,2\n4,3\n',['--station','1'])]:
        f=work/'invalid.csv';f.write_text(data)
        z=subprocess.run([sys.executable,root/'ledger.py','influence',f,*more],capture_output=True)
        assert z.returncode==2 and b'ledger:' in z.stderr and not z.stdout
    # Rational design weights map to valid repeated observations by common scaling.
    from math import lcm
    weights=[F(1,3),F(1,6),F(1,2),F(1,3)]
    ys=[0,2,4,0];xs=list(range(4))
    reference=deletion(ys,weights)
    common=lcm(*(w.denominator for w in weights))
    groups=[[y]*int(w*common) for y,w in zip(ys,weights)]
    actual=cli(work,groups,xs,2)
    for row in actual:
        d=int(row['deleted'])
        assert row['maximum_displacement']==display(reference[d]['exact_score'])
    print('weighted reversal',[(r['exact_score'],r['local_score']) for r in reference])
    print('CLI: eight explicit fixtures with every focused view; 24 random grouped fractional response fixtures; three invalid inputs')
