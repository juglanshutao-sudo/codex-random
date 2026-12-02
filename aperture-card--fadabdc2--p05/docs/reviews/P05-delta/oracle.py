import csv, math, statistics as st, json
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from astropy.io import fits
d=Path('/tmp/fad-delta-p05')
def area(cx,cy,r,i,j):
    xl,xh=max(-r,i-.5-cx),min(r,i+.5-cx)
    lo,hi=j-.5-cy,j+.5-cy
    if xl>=xh:return 0.
    ends=[0]
    for bound in (lo,hi):
        if abs(bound)<r:
            s=math.sqrt(r*r-bound*bound);ends.extend([s,-s])
    def height(u):
        v=math.sqrt(max(0,r*r-u*u))
        return max(0,min(hi,v)-max(lo,-v))
    return quad(height,xl,xh,points=[p for p in ends if xl<p<xh],epsabs=1e-12)[0]
for label,f,h in [('m67','/tmp/apcard-m67.fits',0),('wf','examples/wfpc2.fits',1)]:
    inputs='examples/'+('m67.csv' if h==0 else 'wfpc2.csv')
    with fits.open(f) as hd: plane=hd[h].data
    rows=json.loads((d/(label+'-ledger.json')).read_bytes())['sources']
    for r,target in zip(rows,csv.DictReader(open(inputs))):
        cx,cy,rad,inner,outer=(float(target[k]) for k in ('x','y','radius','sky_inner','sky_outer'))
        iy=range(max(0,int(cy-outer-2)),min(plane.shape[0],int(cy+outer+3)))
        ix=range(max(0,int(cx-outer-2)),min(plane.shape[1],int(cx+outer+3)))
        signal=[];areas=[];sky=[]
        for j in iy:
            for i in ix:
                val=float(plane[j,i])
                if not math.isfinite(val):continue
                w=area(cx,cy,rad,i,j)
                if w>0: signal.append(w*val);areas.append(w)
                if inner**2<=(i-cx)**2+(j-cy)**2<outer**2:sky.append(val)
        for _ in range(5):
            m=st.median(sky);threshold=3*st.median(abs(v-m) for v in sky)/st.NormalDist().inv_cdf(.75)
            keep=[v for v in sky if abs(v-m)<=threshold]
            if len(keep)==len(sky):break
            sky=keep
        net=math.fsum(signal)-st.median(sky)*math.fsum(areas)
        ledger=sum(p['raw_contribution'] or 0 for p in r['pixels'])
        print(r['id'],'own net',round(net,8),'own sky',st.median(sky),'N',len(sky),'net difference',f"{abs(r['net_flux']-net):.3g}",'ledger raw diff',f"{abs(ledger-r['raw_sum']):.3g}",'flags',r['flags'])
        assert abs(r['net_flux']-net)<1e-7 and len(sky)==r['sky_used'] and st.median(sky)==r['sky_median']
