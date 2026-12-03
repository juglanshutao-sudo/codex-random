"""Independent planar construction. Rebuild triangles in grain coordinates and trace connected intervals."""
import itertools
import json
import math
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]

def close(a,b):
    return math.isclose(a,b,abs_tol=1e-8,rel_tol=1e-9)

def test_case(c,model):
    side, width, seam, offset = [c[k] for k in ('side','width','seam','offset')]
    # Actual square triangles. Clip each straight joining side by its parallel stitch line.
    def intersect_y_at_x(poly,x):
        ys=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            if min(a[0],b[0]) <= x <= max(a[0],b[0]) and a[0]!=b[0]:
                ys.append(a[1]+(x-a[0])*(b[1]-a[1])/(b[0]-a[0]))
        return sorted(ys)
    left=intersect_y_at_x([(-side,0),(0,0),(0,side)],-seam)
    right=intersect_y_at_x([(0,0),(0,side),(side,side)],seam)
    shift_x,shift_y= -2*seam, left[0]-right[0]
    assert close(right[1]+shift_y,left[1])
    # The oblique cut edges have intercepts S and dy−dx in y=x+b.
    hi,lo=side,shift_y-shift_x
    near,far=seam,side+shift_y-seam
    def grain_point(b,y): return (y-b,y)
    def on_plate(xy):
        x,y=xy
        return ((x+side+y)/math.sqrt(2),(x+side-y)/math.sqrt(2))
    levels=[hi]
    spacing=math.hypot(width,width)
    while levels[-1]-spacing>=lo-1e-8:
        levels.append(levels[-1]-spacing)
    assert len(levels)-1==model['rows']
    assert close((levels[-1]-lo)/math.sqrt(2),model['remnant'])
    bounds=[(on_plate(grain_point(b,near)),on_plate(grain_point(b,far))) for b in levels]
    for ((lx,ly),(rx,ry)),m in zip(bounds,model['marks']):
        assert all(close(a,b) for a,b in [(lx,m['left']),(rx,m['right']),(ly,m['y']),(ry,m['y'])])
    assert close(math.dist(*bounds[0]),model['span'])
    # Translate R relative to L by the requested number of physical mark spacings,
    # then match both boundary endpoints of each band without index arithmetic.
    L=[p[0] for p in bounds]; R=[p[1] for p in bounds]
    pitch=[b-a for a,b in zip(L[0],L[1])]
    delta=[a-b+offset*g for a,b,g in zip(L[0],R[0],pitch)]
    aligned=[tuple(z+d for z,d in zip(p,delta)) for p in R]
    pairs={(i,j) for i,q in enumerate(aligned) for j,p in enumerate(L) if math.dist(q,p)<1e-8}
    assert pairs=={(p['r'],p['l']) for p in model['pairs']}
    for p in model['pairs']:
        assert close(p['along'],math.dist(R[0],R[p['r']]))
        assert close(p['to'],math.dist(L[0],L[p['l']]))
    joins={(r+1,l+1) for r,l in pairs if (r+1,l+1) in pairs}
    ordered=set()
    for p in model['paths']:
        members=p['members']
        ordered.update(zip(members,members[1:]))
        if p['closed']: ordered.add((members[-1],members[0]))
    assert ordered==joins
    assert sorted(sum([p['members'] for p in model['paths']],[]))==list(range(1,len(levels)))
    assert model['budget']<=model['ceiling']+1e-8

if __name__=='__main__':
    cases=[dict(side=s,width=w,seam=a,offset=k) for s,w,a,k in itertools.product([18,20,32],[1,2.25,2.5],[.125,.25,.375],[-4,-2,-1,0,1,2,3,7,40])]
    cases.append(dict(side=18*2.54,width=2.25*2.54,seam=.25*2.54,offset=1))
    cmd="const p=require('./model.js');const a=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(a.map(p)))"
    models=json.loads(subprocess.check_output(['node','-e',cmd],input=json.dumps(cases),text=True,cwd=ROOT))
    for c,m in zip(cases,models): test_case(c,m)
    ref=next(s for s in models if s['side']==18 and s['width']==2.25 and s['seam']==.25 and s['offset']==1)
    assert close(models[-1]['budget']/2.54,ref['budget'])
    assert close(next(s for s in models if s['side']==20 and s['width']==2.5)['ceiling'],160)
    print(len(cases),'geometric reconstructions agree, including negative, zero and multi-row offsets.')
