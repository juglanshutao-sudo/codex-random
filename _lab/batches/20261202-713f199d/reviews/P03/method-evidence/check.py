"""Run from P03 root. Independent rotation-vector implementation and singular values."""
import csv
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

worst=0.; tested=0
def coords(a,b):
    a=np.radians(a); b=np.radians(b)
    return np.column_stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)])
for case in ('pre','post','partial','uniform','mixed','near_axis'):
    d=Path('evidence')/case
    table=list(csv.DictReader(open(d/'sites.csv')))
    angles=np.array([[float(r[k]) for k in ('dec_deg','inc_deg','strike_deg','dip_deg')] for r in table])
    dec,inc,strike,dip=angles.T
    axis=coords(strike,np.zeros_like(strike)); orig=coords(dec,inc)
    curve=list(csv.DictReader(open(d/'curve.csv')))
    computed=[]
    for r in curve:
        t=-np.radians(dip)*float(r['unfold_pct'])/100
        vs=Rotation.from_rotvec(axis*t[:,None]).apply(orig)
        value=np.linalg.svd(vs,compute_uv=False)[0]**2/len(orig)
        computed.append(value); tested+=1
        worst=max(worst,abs(value-float(r['tau1'])))
    if case in ('partial','uniform'):
        print(case,'span',np.ptp(computed),'endpoint 0 minus 100',computed[20]-computed[120])
print('independent curves, points',6,tested,'max discrepancy',worst)
trials=list(csv.DictReader(open('evidence/trials.csv')))
for case in ('partial','uniform'):
    selected=[r for r in trials if r['case']==case]
    print(case,'status',dict(Counter(r['status'] for r in selected)),'endpoint_pct',dict(Counter(r['endpoint_pct'] for r in selected)))
