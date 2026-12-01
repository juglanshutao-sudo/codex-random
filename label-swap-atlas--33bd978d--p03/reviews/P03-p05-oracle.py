import csv,json,statistics
from pathlib import Path
import numpy as np
import scipy
from scipy.optimize import milp, Bounds, LinearConstraint
p=Path('/tmp/review-p05/label-swap-atlas--33bd978d--p03/evidence')
rows=[r for r in json.loads((p/'runs.json').read_text())['rows'] if r['family'] in ('cluster','corridor')]
maps={m['name']:m for m in json.loads((p/'maps.json').read_text())}
def independent(m):
    rects=[]
    for f in m['features']:
        for corner in f['corners']:
            x,y=f['x']-(f['w'] if 'W' in corner else 0),f['y']-(f['h'] if 'S' in corner else 0)
            x2,y2=x+f['w'],y+f['h']
            if min(x,y)<0 or x2>m['width'] or y2>m['height']:continue
            if any(x<g['x']<x2 and y<g['y']<y2 for g in m['features']):continue
            rects.append((f['i'],x,x2,y,y2))
    cons=[]
    for i,(feature,x,x2,y,y2) in enumerate(rects):
        for j,(other,a,a2,b,b2) in enumerate(rects[:i]):
            if feature==other or (min(x2,a2)>max(x,a) and min(y2,b2)>max(y,b)):
                row=np.zeros(len(rects));row[[i,j]]=1;cons.append(row)
    result=milp(c=-np.ones(len(rects)),integrality=np.ones(len(rects)),bounds=Bounds(0,1),
                constraints=LinearConstraint(np.array(cons),-np.inf,1))
    assert result.success
    return -round(result.fun)
for row in rows:
    if row['order']=='forward':
        value=independent(maps[row['name']])
        assert value==row['methods']['exact']['count'], (row['name'], value)
print('Checked 40 crowded optima with independently generated rectangle pairs and SciPy/HiGHS MILP',scipy.__version__)
for order in ('forward','reverse'):
    s=[r['methods'] for r in rows if r['order']==order]
    g,l,d,o=[sum(r[k]['count'] for r in s) for k in ('first_fit','swap','low_degree','exact')]
    print(order, g,l,d,o, 'recovery', (l-g)/(o-g),'swap vs degree win/tie/loss',
          [sum(f(r['swap']['count']-r['low_degree']['count']) for r in s) for f in (lambda v:v>0,lambda v:v==0,lambda v:v<0)])
