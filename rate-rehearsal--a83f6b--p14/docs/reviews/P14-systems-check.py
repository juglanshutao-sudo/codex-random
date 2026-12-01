import copy, json, itertools,subprocess,sys
from collections import deque,Counter
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
p=(Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/systems-a83'))/'rate-rehearsal--a83f6b--p14'
sys.path.insert(0,str(p))
import model,engine
actors=['B','A','C','I']
edges=[dict(name=n,src=s,dst=d,prod=p,cons=c,initial=i) for n,s,d,p,c,i in [('x','A','B',3,2,0),('y','B','C',1,3,0),('z','C','A',4,2,4),('feedback','C','C',2,2,2),('copy','A','B',3,2,0)]]
def graph(): return dict(actors=actors,channels=edges)
def run(*args,expected):
    o=subprocess.run([sys.executable,'-B','rate.py',*map(str,args)],cwd=p,capture_output=True,text=True)
    print(*args,'->',o.returncode,(o.stderr or o.stdout).strip());assert o.returncode==expected
goal=(3,2,1,1)
def marking(n):
    return {e['name']:e['initial']+n[actors.index(e['src'])]*e['prod']-n[actors.index(e['dst'])]*e['cons'] for e in edges}
def ready(a,m):
    return all(m[e['name']]>=e['cons'] for e in edges if e['dst']==a)
def reachable():
    q=deque([(0,0,0,0)]);seen=set(q)
    while q:
        s=q.popleft(); m=marking(s)
        if s==goal:return True
        for i,a in enumerate(actors):
            if s[i]<goal[i] and ready(a,m):
                t=tuple(k+(j==i) for j,k in enumerate(s))
                if t not in seen:seen.add(t);q.append(t)
    return False
def own(record):
    if record['status']=='inconsistent':
        names={e['name']:e for e in edges};walk=[];r=Fraction(1)
        for n,d in record['walk']:
            e=names[n];s,t=(e['src'],e['dst']) if d==1 else (e['dst'],e['src'])
            if walk:assert walk[-1]==s
            else:walk.append(s)
            walk.append(t); r *= Fraction(e['prod'],e['cons'])**d
        assert walk[0]==walk[-1] and r!=1
        return
    assert tuple(record['repetitions'][k] for k in actors)==goal
    assert reachable()==(record['status']=='periodic')
    n=[0]*4; m=marking(n);peak=m.copy()
    for a in record['firings']:
        i=actors.index(a);assert n[i]<goal[i] and ready(a,m)
        n[i]+=1;m=marking(n);peak={k:max(v,m[k]) for k,v in peak.items()}
    assert peak==record['peaks'] and m==record['marking']
    deficit={a:{e['name']:e['cons']-m[e['name']] for e in edges if e['dst']==a and e['cons']>m[e['name']]} for i,a in enumerate(actors) if n[i]<goal[i]}
    assert deficit==record['shortages']
with TemporaryDirectory() as tmp:
    root=Path(tmp);g=root/'input.json';proof=root/'proof.json';bad=root/'bad.json'
    for status in ['periodic','blocked','inconsistent']:
        if status=='blocked':edges[2]['initial']=3
        if status=='inconsistent':edges[4]['cons']=3
        g.write_text(json.dumps(graph()));run('analyze',g,'-o',proof,expected=0);run('verify',g,proof,'--trace',expected=0)
        r=json.loads(proof.read_text());assert r['status']==status;own(r)
        if status=='periodic':r['firings'][0]='B'
        elif status=='blocked':r['shortages'].pop('B')
        else:r['walk'][0][1]*=-1
        bad.write_text(json.dumps(r));run('verify',g,bad,expected=2)
    edges[4]['cons']=2
    counts=Counter()
    for v in itertools.product(range(4),range(3),range(6),range(4),range(4)):
        for x,i in zip(edges,v):x['initial']=i
        r=engine.analyze(model.parse(graph()));own(r);counts[r['status']]+=1
    print('independent BFS small 3-actor cycle, parallel edge, self-loop, isolate',counts)
# Linux instrumentation models a filesystem that refuses rename while a handle is open.
import os
from unittest.mock import patch
import rate
if Path('/proc/self/fd').is_dir():
    with TemporaryDirectory() as d:
        source=p/'examples/framer.json';target=Path(d)/'proof.json';target.write_text('old')
        original=os.replace
        def require_closed(src,dst):
            if any(os.path.realpath('/proc/self/fd/'+name)==str(src) for name in os.listdir('/proc/self/fd')):
                raise PermissionError('source descriptor open at rename')
            original(src,dst)
        with patch.object(rate.os,'replace',require_closed):
            try:
                rate.write_proof(target,engine.analyze(model.parse(model.read_json(source))),source)
            except OSError as exc:
                print('rename portability check',exc,'previous output',target.read_text())
            else:
                print('rename portability check: passed')
