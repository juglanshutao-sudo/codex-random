# Independent P04 method and implementation review

Reviewer `/root/transit`, 2026-12-01. No involvement in implementation. Checked `winding-census--4e0021--p04` in `ecaf3cdcd419a8342ad9e60361a84bde7f704250`, tree `a1bf5d713cc71caee56a85015a3161d8bc01e87e`. I tested the exact winding-area histogram, proper and improper intersections, rational coordinate parsing in normal CLI use, and replay of the registered experiment. Environment was Linux, CPython 3.12.14, standard library only.

```sh
git -C /workspace/heliograph archive 'ecaf3cdcd419a8342ad9e60361a84bde7f704250:winding-census--4e0021--p04' | tar x -C /tmp/transit-p04-U99e3n
cd /tmp/transit-p04-U99e3n
python -B independent.py
python -B -m unittest -v
python -B study.py > rebuilt-study.json
cmp evidence/study.json rebuilt-study.json
python -B census.py area examples/star.json --bands > rebuilt-star.json
cmp evidence/star-bands.json rebuilt-star.json
```

Both `cmp` commands exited 0. All seven archive tests passed. The independent driver, reproduced below, ran the archive CLI by subprocess with JSON on standard input. None of its expected values came from `geometry.py`.

## Method and worked examples

`prepare` includes all vertex heights and all proper edge-intersection heights inside the overlapping vertical ranges. In each open slab, two distinct supporting lines cannot exchange horizontal order. Two edges coincident at the midpoint must therefore lie on the same supporting line throughout that slab. Summing their signed increments handles partial retracings, since each change in which segments exist is already a cut. The left-to-right sweep and trapezoid-width integral then recover the exact area of each bounded band. Horizontal edges and slab boundaries have zero planar area; `winding_at` separately reports boundary membership before counting ray crossings. The signed shoelace identity is a useful aggregate check, but could hide equal and opposite errors in individual classes. I compared individual unsigned class areas using a different construction.

* A bow tie through `(0,0), (3,3), (0,3), (5,0)` intersects at `(15/8,15/8)`. Two triangles give areas `75/16` at winding −1 and `27/16` at +1. The CLI produced both exact fractions and the required `15/8` height.
* I combined an 8-unit rectangle, an oppositely oriented 2-unit rectangle partly sharing its lower edge, and a collinear 1→3→2→1 retracing. The map `(x+2y/7, 3x/5+y)` turns the shared edge oblique and scales area by `29/35`. Observed class +1 area `174/35`, as predicted. Separate forward and reversed zero-area collinear contours and a repeated singleton produced an empty histogram.
* For 54 triples of arbitrary oriented rational triangles, I independently clipped convex polygons by exact half-planes. I computed all seven nonempty subset intersection areas and subtracted proper supersets to recover disjoint membership regions. Summing by signed triangle membership gives the winding histogram without a slab sweep, point-sampling classifier or directed shoelace identity for the whole arrangement. All 54 exact histograms agreed. These reports included 1,811 bounded bands and classes ±1, ±2, ±3. Seed 683, case 1 produced `−1: 680670323/958118700`, `+1: 2372186169049/2565841878600`, `+2: 733979/2249520`.

## Disposition

Pass for the reviewed planar, directed, rational, polygonal method and for the checkpoint's reported study outputs. One packaging issue: the frozen tree contains the 9,499-byte generated `__pycache__/geometry.cpython-312.pyc` (blob `6809b19c43819f90d74f7b558b212f9bd3cc2d7b`). Remove the interpreter-specific cache from distributed source and add a local ignore rule. Rerun the seven tests and compare the two generated reports from a fresh checkout after removal. The triangular comparison tests arbitrary oblique intersections and winding signs; it does not independently prove every input topology. Runtime on very large, dense arrangements was outside this role.

<details><summary>Exact independent test driver used above</summary>

```python
from collections import defaultdict
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path
import json, random, subprocess, sys


def product(a,b): return a[0]*b[1]-a[1]*b[0]
def sub(a,b):return a[0]-b[0],a[1]-b[1]
def area2(p):return sum(product(a,b) for a,b in zip(p,p[1:]+p[:1])) if p else 0
def orient(a,b,c):return product(sub(b,a),sub(c,a))
def clip(p,polygon):
 for a,b in zip(polygon,polygon[1:]+polygon[:1]):
  out=[]
  for s,t in zip(p,p[1:]+p[:1]):
   u=orient(a,b,s);v=orient(a,b,t)
   if (u<0)!=(v<0):
    k=Q(u,u-v); out.append((s[0]+k*(t[0]-s[0]),s[1]+k*(t[1]-s[1])))
   if v>=0:out.append(t)
  p=out
 return p

def expected(polys, signs):
 # Partition three convex polygons by exact membership using inclusion/exclusion.
 exact={}; sums=defaultdict(Q)
 for n in range(len(polys),0,-1):
  for subset in combinations(range(len(polys)),n):
   mask=set(subset); p=polys[subset[0]]
   for j in subset[1:]:p=clip(p,polys[j])
   net=abs(Q(area2(p),2))-sum(v for k,v in exact.items() if mask<k)
   assert net>=0
   exact[frozenset(mask)]=net
   k=sum(signs[i] for i in subset)
   if k and net:sums[str(k)]+=net
 return {k:str(v) for k,v in sums.items()}

def assess(contours,expect,extra=()):
 doc={'contours':[[[str(x),str(y)] for x,y in p] for p in contours]}; inp=json.dumps(doc)
 cmd=[sys.executable,'-B','census.py','area','-','--bands']; out=json.loads(subprocess.check_output(cmd,input=inp,text=True))
 assert out['area_by_winding']==expect,(doc,expect,out['area_by_winding']);assert all(x in out['cuts_y'] for x in extra)
 return out

bow=[(0,0),(3,3),(0,3),(5,0)];print('bow',assess([bow],{'1':'27/16','-1':'75/16'},['15/8'])['area_by_winding'])
# Rectangles combined in opposite directions while sharing only part of an oblique edge after shear.
rect=[(0,0),(4,0),(4,2),(0,2)]; subr=[(1,0),(1,1),(3,1),(3,0)];spur=[(1,0),(3,0),(2,0),(1,0)];
f=lambda p:[(x+Q(2,7)*y,Q(3,5)*x+y) for x,y in p];print('collinear',assess([f(rect),f(subr),f(spur)],{'1':str(6*Q(29,35))})['area_by_winding']);print('degenerate',assess([f(spur),f(spur)[::-1],[(0,0)]*3],{})['area_by_winding'])
r=random.Random(683); checks=0; bands=0; classes=set(); exemplar=None
for no in range(54):
 polys=[];signs=[]
 for j in range(3):
  p=[]
  while not area2(p): p=[(Q(r.randint(-5,5),3),Q(r.randint(-5,5),5)) for _ in range(3)]
  if area2(p)<0:p.reverse()
  polys.append(p); signs.append(r.choice([-1,1]))
 target=expected(polys,signs); paths=[p if s==1 else p[::-1] for p,s in zip(polys,signs)]; t=assess(paths,target)
 bands+=t['bounded_band_count']; classes.update(target);checks+=1
 if exemplar is None and '2' in target and '-1' in target: exemplar=(no,target)
print('54 three-triangle fields:',checks,'bands',bands,'classes',sorted(classes),'example',exemplar)
```

</details>
