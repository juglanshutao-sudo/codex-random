"""Independently evaluate the two-impulse measurements from a closed-form DFT."""
from pathlib import Path
import csv,math,sys
import numpy as np

root=Path(sys.argv[1])
worst=0.
equal=0
with (root/'geometry/alignments.csv').open() as f:
    rows=list(csv.DictReader(f))
for r in rows:
    n,h,l,rr=(int(r[k]) for k in ('size','hop','left','right'))
    centers=np.arange(0,1025,h)
    u,v=l-centers+n//2,rr-centers+n//2
    idx=np.arange(n)
    if r['window']=='gaussian':
        w=np.exp(-.5*((idx-(n-1)/2)/(n/6))**2)
    else:
        w=np.sin(math.pi*idx/(n-1))**2
        w[[0,-1]]=0
    shared=(u>=0)&(v<n)
    if r['window']=='hann':
        shared&=(u>0)&(v<n-1)
    frame_centers=list(centers[shared])
    assert frame_centers==[int(x) for x in r['shared_centers'].split()]
    aa=1.25*w[u[shared],None]
    bb=.68*w[v[shared],None]
    phase=np.exp(-2j*np.pi*idx[:n//2+1]*(rr-l)/n)
    d=np.linalg.norm((abs(aa+bb*phase)-abs(aa-bb*phase))/math.sqrt(n))
    assert int(r['exact_equal'])==int(len(frame_centers)==0)
    equal+=not frame_centers
    worst=max(worst,abs(d-float(r['distance'])))
assert equal==1808 and len(rows)==4320 and worst<1e-13
print('closed-form two-impulse DFT: equal / all, maximum distance difference',equal,len(rows),worst)
with (root/'controls/templates.csv').open() as f:
    fixed=[r for r in csv.DictReader(f) if r['mode']=='fixed_bridge' and float(r['bridge'])==.01]
p=[.5*math.erfc(float(r['distance'])/(.06*math.sqrt(2))) for r in fixed]
print('fixed bridge .01: theoretical mean / observed errors / draws',np.mean(p),sum(int(r['errors']) for r in fixed),sum(int(r['draws']) for r in fixed))
assert len(p)==24
