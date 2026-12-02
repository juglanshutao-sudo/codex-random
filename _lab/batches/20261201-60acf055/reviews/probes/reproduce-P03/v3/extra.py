import csv,json,math,pathlib,subprocess,sys
import numpy as np
src,d=map(pathlib.Path,sys.argv[1:]);sys.path.insert(0,str(src))
from diagnostics import directional_limits
from geometry import Shape
data={'shapes':[{'id':'e','kind':'ellipse','width':32,'height':8}],'angles_deg':[-1e-16,0],
      'pitches':[1],'phases':[0,.25]}
config=d/'tiny.json';config.write_text(json.dumps(data))
subprocess.run([sys.executable,'-B',str(src/'gauge.py'),'sweep',str(config),str(d/'tiny-sweep')],check=True)
with (d/'tiny-sweep'/'raw.csv').open() as f:rows=list(csv.DictReader(f))
assert len(rows)==24
for r,s in zip(rows[:12],rows[12:]):assert {k:v for k,v in r.items() if k!='angle_deg'}=={k:v for k,v in s.items() if k!='angle_deg'}
points=np.arange(100_000)*(2*math.pi/100_000)
norms=np.array([[math.cos(math.radians(deg)),math.sin(math.radians(deg))] for deg in (0,90,45,135)])
maxdiff=0;N=0
for kind in ['circle','ellipse','rectangle']:
    w,h=(17,17) if kind=='circle' else (17,3)
    base=np.array([[w*x/2,h*y/2] for x,y in [(1,1),(1,-1),(-1,1),(-1,-1)]]) if kind=='rectangle' else np.column_stack((w/2*np.cos(points),h/2*np.sin(points)))
    for a in [-1e-16,0,13.4,45,179.9,360.75]:
        t=math.radians(a);R=np.array([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]])
        widths=np.ptp((base@R.T)@norms.T,axis=0);axis=widths[:2].sum()
        expected=[2*axis,math.pi*axis/2,math.pi*sum(widths)/4]
        got=directional_limits(Shape(kind,w,h),a)
        for k,v in zip(['edges','crofton2','crofton4'],expected):maxdiff=max(maxdiff,abs(got[k]-v));assert abs(got[k]-v)<1e-7;N+=1
print('tiny sweep rows match for all 12 method/phase pairs;',N,'projection-limit checks max absolute difference',maxdiff)
