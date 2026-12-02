import csv,itertools,json,math,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.special import ellipe

root=Path(sys.argv[1])
d=json.loads((root/'design.json').read_text())
groups=defaultdict(list)
with (root/'raw.csv').open() as f:
    for r in csv.DictReader(f):
        groups[(r['shape_id'],*(float(r[k]) for k in ('pitch','angle_deg','phase_x','phase_y')))].append(r)
shapes={s['id']:s for s in d['shapes']}
assert set(groups)==set(itertools.product(shapes,d['pitches'],d['angles_deg'],d['phases'],d['phases']))
worst_truth_ratio=0; reversal=0; datasets=defaultdict(list)
for (name,h,deg,px,py),rows in groups.items():
    s=shapes[name]; a,b=s['width']/2,s['height']/2
    m=math.ceil(math.hypot(a,b)/h)+3
    y,x=np.mgrid[-m:m+1,-m:m+1]; X=(x-px)*h; Y=(y-py)*h
    angle=math.radians(deg); u=X*math.cos(angle)+Y*math.sin(angle); v=-X*math.sin(angle)+Y*math.cos(angle)
    if s['kind']=='circle': mask=(X*X+Y*Y <= a*a*(1+4e-15)); truth=2*math.pi*a
    elif s['kind']=='rectangle': mask=(np.abs(u)<=a*(1+2e-15)) & (np.abs(v)<=b*(1+2e-15)); truth=4*(a+b)
    else: mask=(u/a)**2+(v/b)**2<=1+4e-15; truth=4*max(a,b)*ellipe(1-(min(a,b)/max(a,b))**2)
    counts=[np.count_nonzero(mask!=np.roll(mask,shift,axis=(0,1))) for shift in ((0,1),(1,0),(1,1),(1,-1))]
    expected=[h*sum(counts[:2]),math.pi*h*sum(counts[:2])/4,math.pi*h*(sum(counts[:2])+sum(counts[2:])/math.sqrt(2))/8]
    scored={}
    for r in rows:
        assert counts==[int(r[k]) for k in ('cross_h','cross_v','cross_dplus','cross_dminus')]
        assert int(r['pixels'])==mask.sum()
        bound=float(r['quad_bound']); err=abs(truth-float(r['truth']))
        if bound: worst_truth_ratio=max(worst_truth_ratio,err/bound)
        assert err<=bound+4*math.ulp(truth)
        i=('edges','crofton2','crofton4').index(r['method'])
        assert abs(float(r['estimate'])-expected[i])<1e-12
        scored[r['method']]=abs(expected[i]/truth-1)*100
        if h==1 and name in ('oval_2_1','oval_4_1'):
            datasets[name,r['method']].append(scored[r['method']])
    reversal+=int(scored['crofton4']>=scored['crofton2'])
print('verified poses',len(groups),'H2 counterexamples',reversal,'max truth error/truncation bound',worst_truth_ratio)
for k,vs in sorted(datasets.items()): print(k,len(vs),round(sum(vs)/len(vs),4),round(max(vs),4))
