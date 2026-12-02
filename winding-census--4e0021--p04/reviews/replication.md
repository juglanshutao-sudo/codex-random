# Independent replication and counterexamples

Reviewer /root/flash. Scope solely numerical replication for P04 at ecaf3cdcd419a8342ad9e60361a84bde7f704250. No role in its implementation. Review on 2026-12-01 UTC using CPython 3.12.14, Linux and the standard library. The tested source was a fresh archive of the immutable project subtree. The repository-wide archive pathspec prompted an unavailable promisor fetch, so I used the exact same commit’s subtree object.

```sh
d=$(mktemp -d /tmp/p04-flash.XXXXXX)
git archive ecaf3cdcd419a8342ad9e60361a84bde7f704250:winding-census--4e0021--p04 | tar -x -C "$d"
cd "$d"
python -m unittest -v
python study.py > /tmp/p04-rep-study.json
cmp /tmp/p04-rep-study.json evidence/study.json
python census.py area examples/star.json --bands > /tmp/p04-rep-star.json
cmp /tmp/p04-rep-star.json evidence/star-bands.json
sha256sum /tmp/p04-rep-study.json /tmp/p04-rep-star.json
```

The seven tests passed. Both comparisons returned 0. SHA-256 digests were `aee2aaf051f23b8d27452e4f0afacf1ee456b0274e3d968d5d5616f695f6dcd3` for the study and `c0ddae30b1e0796c0bb44fca890d1f7cf502037f6ad2a45660be0d752637ca90` for the band certificate. The working directory was /tmp/p04-flash.ot1tR5.

## Independent computation

I split each contour edge at intersections and overlap endpoints, then visited every unique undirected fragment. I sampled the winding on opposite sides of its midpoint with a rational normal offset small enough to stay in the adjacent cells. For each class I added the oriented boundary contribution det(a,b)/2 on its left and subtracted it on its right. This applies Green’s theorem without the product’s height slabs, midpoint band widths or point classifier. The checker below reads raw JSON and invokes the public CLI on fresh cases. It imports no project modules. For the grids I recalculated sample hits and errors using horizontal ray crossings and an explicit boundary detector.

All 56 stored area histograms agreed exactly. Both grid hit counts and boundary counts agreed on all 96 grids. The computed error differences matched all 48 stored rational values, including 19 improvements, 26 ties and 3 regressions. The nested disagreements 4 and 0 and the worst case compound5x2-06 with deterioration 1/144 reproduce. The aggregate point count of 2,065 was regenerated through the published study.

The independent script then covered 48 fresh seed-26387 multi-contour fixtures and five named constructions. All 53 fresh CLI results matched. Notable class areas were:

| Input | Exact class → area |
|---|---|
| Collinear walk and duplicate vertex | empty |
| Two rectangles sharing partial collinear edges | +1 → 7, +2 → 4 |
| Six-edge multiply crossing walk | −2 → 31/35, −1 → 3518/385, +1 → 76/11 |
| Rational oblique bow tie traversed twice | −2 → 58/69, +2 → 315/92 |
| Intersecting bow ties with a multiway node | −1 → 5, +1 → 5 |

No numerical defect was found in this scope. Disposition: accept the reported finite rational results and the grid counterexamples. The test does not bound resources on adversarially large denominators or numbers of segments, and it does not establish renderer behavior for curves. If the sweep, ray or generator changes, re-run both byte comparisons and the independent code.

## Reproduction program

Save the following in the extracted directory as oracle.py and run `python oracle.py`. Its three final totals are 56 recorded, 53 fresh, and 48 grid pairs.

```python
from fractions import Fraction as F
from itertools import combinations, pairwise
from collections import defaultdict,Counter
import json, subprocess, random

def sub(a,b): return (a[0]-b[0],a[1]-b[1])
def trans(p,d,t): return (p[0]+t*d[0],p[1]+t*d[1])
def cross(a,b): return a[0]*b[1]-a[1]*b[0]
def frac(s):
    return [[tuple(map(F,p)) for p in path] for path in s]
def edges(paths):
    return [(a,b) for path in paths for a,b in pairwise(path+[path[0]]) if a!=b]
def wind(p,segs):
    n=0
    for a,b in segs:
        side=cross(sub(b,a),sub(p,a))
        if a[1]<=p[1]<b[1] and side>0: n+=1
        if b[1]<=p[1]<a[1] and side<0: n-=1
    return n

def independent(raw):
    segs=edges(frac(raw))
    cuts=[{a,b} for a,b in segs]
    for (j,(a,b)),(k,(c,d)) in combinations(enumerate(segs),2):
        u,v,w=sub(b,a),sub(d,c),sub(c,a)
        det=cross(u,v)
        if det:
            t,h=cross(w,v)/det,cross(w,u)/det
            if 0<=t<=1 and 0<=h<=1:
                p=trans(a,u,t); cuts[j].add(p);cuts[k].add(p)
        elif cross(w,u)==0:
            for p in {a,b,c,d}:
                if min(a,b)<=p<=max(a,b) and min(c,d)<=p<=max(c,d):
                    cuts[j].add(p);cuts[k].add(p)
    pieces={s for nodes in cuts for s in pairwise(sorted(nodes))}
    area=defaultdict(F)
    for a,b in pieces:
        u=sub(b,a); mid=trans(a,u,F(1,2)); normal=(-u[1],u[0])
        # Distance to the nearest intersected supporting line, in units of normal.
        # Collinear normal lines can meet the probe at an endpoint; their endpoints
        # bound the probe length as well.
        clearance=[F(1)]
        for c,d in segs:
            v=sub(d,c); det=cross(normal,v)
            if det: clearance.append(abs(cross(sub(c,mid),v)/det))
            elif cross(sub(c,mid),normal)==0:
                axis=0 if normal[0] else 1
                clearance.extend(abs((p[axis]-mid[axis])/normal[axis]) for p in (c,d))
        h=min(x for x in clearance if x)/2
        L=wind(trans(mid,normal,h),segs);R=wind(trans(mid,normal,-h),segs)
        area[L]+=cross(a,b)/2;area[R]-=cross(a,b)/2
    return {str(w):str(A) for w,A in area.items() if w and A}

rows=json.load(open('evidence/study.json'))['results']
for r in rows:
    assert independent(r['contours'])==r['exact']['area_by_winding'],r['case']
print('All',len(rows),'stored histograms agree independently')
cases={
 'collinear': [[[0,0],[2,2],[2,2],[7,7],[0,0]]],
 'partial': [[[0,0],[3,0],[3,3],[0,3]],[[1,0],[4,0],[4,2],[1,2]]],
 'crossing': [[[0,0],[5,5],[0,6],[4,0],[-2,4],[6,3]]],
 'oblique-double': [[['1/2','1/3'],[3,3],[0,4],[2,0]]*2],
 'multiway': [[[0,0],[4,4],[0,4],[4,0]],[[2,-1],[2,5],[5,2],[-1,2]]]}
rng=random.Random(26387)
for i in range(48):
    cases[str(i)]=[[[rng.randrange(-3,4),rng.randrange(-3,4)] for j in range(7)] for k in range(1+i%3)]
for name,raw in cases.items():
    report=json.loads(subprocess.check_output(['python','census.py','area','-'],input=json.dumps({'contours':raw}).encode()))
    expected=independent(raw)
    assert expected==report['area_by_winding'],(name,expected,report)
    if not name.isdigit(): print(name,expected)
print('All',len(cases),'new histograms agree independently')
counts=Counter()
for r in rows:
    if r['family']=='curated':continue
    paths=frac(r['contours'])
    segs=edges(paths)
    xs,ys=zip(*(p for path in paths for p in path))
    changes=[]
    for N in (6,12):
        hits=boundary=0
        for i in range(N):
            x=min(xs)+(F(i)+F(11,29))*(max(xs)-min(xs))/N
            for j in range(N):
                p=x,min(ys)+(F(j)+F(17,31))*(max(ys)-min(ys))/N
                if any(cross(sub(b,a),sub(p,a))==0 and min(a,b)<=p<=max(a,b) for a,b in segs):
                    boundary+=1
                elif (w:=wind(p,segs))!=0 and w%2==0: hits+=1
        assert (hits,boundary)==(r[f'grid_{N}']['hits'],r[f'grid_{N}']['boundary_hits'])
        box=(max(xs)-min(xs))*(max(ys)-min(ys))
        changes.append(abs(F(hits,N*N)-F(r['exact']['disagreement_area'])/box))
    diff=changes[1]-changes[0]
    counts['worse' if diff>0 else 'better' if diff<0 else 'tie']+=1
    assert str(diff)==r['error_change']
print('Grid reproduction:',counts)

```
