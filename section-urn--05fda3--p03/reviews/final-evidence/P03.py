import csv,itertools,json,math,sys
from pathlib import Path
import numpy as np

# An independent active-set enumeration using the physical half-chord lengths.
# For four classes each vertex has normalization plus three binding inequalities.
folder=Path(sys.argv[1]); radii=np.array([1.,1.4,2.,3.]); t=.8
def chord(x): return np.sqrt(np.maximum(0,(radii-x)*(radii+x)))
visible=chord(t)
def vertices(edges, cdf, eps):
    constraints=list(-np.eye(4))
    for x,y in zip(edges,cdf):
        cap=visible-chord(x)
        constraints.extend([cap-(y+eps)*visible,(y-eps)*visible-cap])
    A=np.array(constraints); pts=[]
    for rows in itertools.combinations(A,3):
        mat=np.vstack([np.ones(4),*rows]);
        if np.linalg.matrix_rank(mat,1e-12)<4: continue
        p=np.linalg.solve(mat,[1,0,0,0]);
        if max(A@p)<1e-10: pts.append(p[0])
    return min(pts),max(pts)

result=json.loads((folder/'result.json').read_text()); worst=0.; total=0
for plan in result['conditional_plans']:
    p=np.array(plan['scenario']); vals=[]
    cases=[(None,[2.],plan['base_range'])]+[(d['cut'],d['edges'][1:-1],d['range']) for d in plan['candidates_by_gain']]
    for cut,inside,bound in cases:
        cdf=[1-chord(x)@p/(visible@p) for x in inside]
        lo,hi=vertices(inside,cdf,0); total+=1; worst=max(worst,abs(lo-bound['min']),abs(hi-bound['max']))
        vals.append((cut,round(lo,7),round(hi,7)))
    print('independently enumerated exact ranges',vals)
for row in csv.DictReader((folder/'finite.csv').open()):
    counts=json.loads(row['counts']); edges=sorted([2.,float(row['cut'])] if row['cut'] else [2.]); n=int(row['n'])
    cdf=np.cumsum(counts)[:-1]/n; eps=math.sqrt(math.log(40)/(2*n)); lo,hi=vertices(edges,cdf,eps)
    worst=max(worst,abs(lo-float(row['minimum'])),abs(hi-float(row['maximum'])));total+=1
print('Independent exact and finite polytope range pairs:',total,'worst difference:',worst)
assert total==204 and worst<1e-9
