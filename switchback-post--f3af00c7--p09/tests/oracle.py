"""Independent rational control: sample each open split interval, then its endpoints.
Use parametric oriented gates and layer-by-layer reachability for a small course."""
from collections import deque
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json
import random
import subprocess

ROOT = Path(__file__).resolve().parents[1]
def js(code, data=None):
    return json.loads(subprocess.check_output(['node', '-e', code], cwd=ROOT,
                     input=json.dumps(data).encode() if data is not None else None))
def cover(p, q, roads):
    delta = [b - a for a, b in zip(p, q)]
    cuts = {F(0), F(1)}
    for k, v in enumerate(delta):
        if not v:
            continue
        for bound in {r[i] for r in roads for i in (k, k+2)}:
            t = F(bound-p[k], v)
            if 0 < t < 1:
                cuts.add(t)
    cuts = sorted(cuts)
    for t in cuts + [(s+e)/2 for s,e in zip(cuts,cuts[1:])]:
        x,y = (p[k]+t*delta[k] for k in range(2))
        if not any(a<=x<=c and b<=y<=d for a,b,c,d in roads):
            return False
    return True

def advance(c, p, q, progress):
    if not cover(p,q,c['roads']):
        return None
    hits=[]
    for i,g in enumerate(c['gates']):
        k=g['axis']
        delta=q[k]-p[k]
        if delta*g['dir']<=0:
            continue
        t=(F(g['at'])-p[k])/delta
        other=p[1-k]+t*(q[1-k]-p[1-k])
        if 0<t<=1 and g['lo']<=other<=g['hi']:
            hits.append((t,i))
    for t,i in sorted(hits):
        if i==progress:
            progress+=1
    return progress

def small_search(c):
    start=(*c['start'],0,0,0)
    queue=deque([(start,0)])
    seen={start}
    while queue:
        (x,y,vx,vy,g),d=queue.popleft()
        for ax,ay in product(range(-1,2),repeat=2):
            dx,dy=vx+ax,vy+ay
            q=x+dx,y+dy
            j=advance(c,(x,y),q,g)
            if j is None:
                continue
            if j==len(c['gates']):
                return d+1
            s=(*q,dx,dy,j)
            if s not in seen:
                seen.add(s)
                queue.append((s,d+1))
    return None

courses=js("console.log(JSON.stringify(require('./courses')))")
rng=random.Random(2462)
cases=[]
for c in courses:
    for _ in range(500):
        p=[rng.randrange(c['cols']+1),rng.randrange(c['rows']+1)]
        q=[rng.randrange(c['cols']+1),rng.randrange(c['rows']+1)]
        g=rng.randrange(len(c['gates']))
        cases.append([c['id'],p,q,g])
    rec=json.loads((ROOT/'examples'/f"{c['id']}-optimal.json").read_text())
    g=0
    for p,q in zip(rec['points'],rec['points'][1:]):
        g=advance(c,p,q,g)
        assert g is not None
    assert g==len(c['gates'])
results=js("""const r=JSON.parse(require('fs').readFileSync(0,'utf8')),e=require('./engine'),all=require('./courses');
console.log(JSON.stringify(r.map(([id,p,q,gate])=>{const c=all.find(c=>c.id===id),s=e.step(c,{p,v:q.map((n,i)=>n-p[i]),gate,status:'running'},[0,0]);return s.status==='crash'?null:s.gate})))""",cases)
for (id,p,q,g),result in zip(cases,results,strict=True):
    c=next(c for c in courses if c['id']==id)
    assert advance(c,p,q,g)==result,(c['id'],p,q,g)
tiny={'start':[1,1],'roads':[[0,0,4,2],[3,0,5,4]],'gates':[
    {'axis':0,'dir':1,'at':1.5,'lo':0,'hi':2},{'axis':1,'dir':1,'at':2.5,'lo':3,'hi':5}]}
official=js("let c=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(require('./engine').solve(c).actions.length)",tiny)
assert small_search(tiny)==official
print(f'Fraction oracle: {len(cases)} segment/gate results, 3 winning traces and tiny optimality ({official} strokes) agree.')

# Verify the real browser's downloaded practice sheet without using its state or
# move validator. Recover velocity/acceleration from successive paper points.
course=next(c for c in courses if c['id']=='exchange')
points=[tuple(map(int,l.split(','))) for l in (ROOT/'evidence/branch-points.txt').read_text().splitlines()]
assert points[0]==tuple(course['start'])
v=(0,0); passed=0
for p,q in zip(points,points[1:]):
    new_v=tuple(b-a for a,b in zip(p,q))
    assert all(abs(b-a)<=1 for a,b in zip(v,new_v))
    passed=advance(course,p,q,passed)
    assert passed is not None
    v=new_v
assert (len(points)-1,points[-1],v,passed)==(13,(15,13),(3,0),3)
print('Browser-exported paper branch: 13 strokes, final (15,13), velocity (3,0), three forward stamps. PASS')
