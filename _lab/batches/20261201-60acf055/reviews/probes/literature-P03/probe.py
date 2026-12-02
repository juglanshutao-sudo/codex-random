import sys,csv,math,statistics,itertools
from collections import defaultdict
from pathlib import Path
from scipy.special import ellipe
s=Path(sys.argv[1])
D=list(csv.DictReader((s/'evidence/study/raw.csv').open()))
errs=defaultdict(dict); h1=defaultdict(list); mx=0
for r in D:
    h,w,b,theta,px,py=map(float,[r[x] for x in ['pitch','width','height','angle_deg','phase_x','phase_y']])
    k=r['kind']
    truth=2*(w+b) if k=='rectangle' else 2*w*ellipe(1-(b/w)**2)
    mx=max(mx,abs(float(r['truth'])-truth))
    assert abs(float(r['truth'])-truth)<=max(2e-13,float(r['quad_bound']))
    if r['method']=='edges' and (theta==33.75 and px==0.25 and py==0.75 or theta==45 and px==0 and py==0):
        ca,sa=math.cos(math.radians(theta)),math.sin(math.radians(theta))
        pts=set()
        for x,y in itertools.product(range(-65,66),repeat=2):
            X,Y=h*(x-px),h*(y-py)
            u=abs((X*ca+Y*sa)/(w/2))
            v=abs((-X*sa+Y*ca)/(b/2))
            if (max(u,v) if k=='rectangle' else math.hypot(u,v)) <= 1+8*math.ulp(1.0): pts.add((x,y))
        counts=[len(pts.symmetric_difference({(x+dx,y+dy) for x,y in pts})) for dx,dy in [(1,0),(0,1),(1,1),(-1,1)]]
        assert counts==[int(r[x]) for x in ('cross_h','cross_v','cross_dplus','cross_dminus')]
    A,B,C,E=[int(r[x]) for x in ('cross_h','cross_v','cross_dplus','cross_dminus')]
    m=r['method']; est={'edges':h*(A+B),'crofton2':math.pi*h*(A+B)/4,'crofton4':math.pi*h*(A+B+(C+E)/math.sqrt(2))/8}[m]
    err=100*abs(est-truth)/truth
    assert abs(float(r['abs_relative_pct'])-err)<1e-11
    errs[r['shape_id'],h,theta,px,py][m]=err
    if w==32 and b in (8,16) and h==1: h1[b,m].append(err)
print(len(D),'raw rows;',len(errs),'poses; maximum absolute truth error',mx)
for k,v in sorted(h1.items()): print(k, round(statistics.mean(v),6),round(max(v),6))
print('nonimproving',sum(v['crofton4']>=v['crofton2'] for v in errs.values()),'worst reversal',max((v['crofton4']-v['crofton2'],k) for k,v in errs.items()))
