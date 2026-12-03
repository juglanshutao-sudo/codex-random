"""Rebuild fields and infer phases via independently centered regressions."""
import csv
import json
from pathlib import Path
import sys
import numpy as np


def phase(y, d):
    angles=np.arange(4)*np.deg2rad(d)
    # Eliminate the unknown constant background before estimating both quadratures.
    basis=np.stack([np.cos(angles),np.sin(angles)],axis=1)
    basis-=basis.mean(axis=0)
    solution=np.linalg.lstsq(basis,y-y.mean(axis=0),rcond=None)[0]
    return np.angle(solution[0]-1j*solution[1])


def circular(phi, real):
    return np.angle(np.exp(1j*(phi-real)))


root=Path(sys.argv[1])/'evidence/v3'
summary=json.loads((root/'findings.json').read_text())
records=list(csv.DictReader((root/'centers.csv').open()))
with np.load(root/'raw_centers.npz') as f:
    clean, true, white, groups, seeds=(f[k] for k in ['clean','truth_rad','white','base_center_span_h','seeds'])
for i,seed in enumerate(seeds):
    np.testing.assert_array_equal(white[i],np.random.default_rng(seed).standard_normal((4,16,24)))
x,y=np.meshgrid(np.linspace(-1,1,24),np.linspace(-1,1,16))
shape=.68*x+.23*np.sin(1.7*y)+.09*np.cos(3*x+y)
shape=(shape-shape.min())/(shape.max()-shape.min())-.5
amp=.28+.05*np.cos(x+y)
amp[np.square((x+.36)/.33)+np.square((y-.12)/.48)<1]*=.09
for i,(center,span,h) in enumerate(groups):
    ref_phase=np.deg2rad(center)+span*shape
    np.testing.assert_allclose(true[i],ref_phase,atol=2e-15)
    angle=ref_phase[None,:,:]+np.deg2rad(102)*np.arange(4)[:,None,None]
    expected=.50+.045*y+amp*(np.cos(angle)+h*np.cos(2*angle+.6))
    np.testing.assert_allclose(clean[i],expected,atol=2e-15)
found=[]
flats=[]
for r in records:
    i,j=int(r['base_id']),int(r['noise_id'])
    center,span,h=groups[i]
    noise=float(r['noise'])
    raw=(clean[i]+noise*white[j]).reshape(4,-1)
    mask=np.abs((raw[0]-raw[2])+1j*(raw[3]-raw[1])) >= .18
    real=true[i].ravel()[mask]
    val={}
    for name,d in [('fixed',90),('known',102),('shared',r['step_hat_deg'])]:
        if d=='':
            assert r['status']=='flat'
            flats.append(int(center))
            continue
        error=circular(phase(raw,float(d))[mask],real)
        val[name]=np.sqrt(np.mean(error**2))
        for metric, expected in [('rmse_rad',val[name]),('p95_rad',np.quantile(abs(error),.95)),
                                 ('circular_bias_rad',np.angle(np.mean(np.exp(1j*error))))]:
            assert abs(expected-float(r[f'{name}_{metric}'])) < 1e-12
    if noise==0 and span==.12 and h==.14:
        found.append((center, float(r['step_hat_deg']), val['fixed']-val['shared']))
test=summary['harmonic_narrow_noiseless']
assert sum(abs(102-d)>=5 for c,d,g in found)==test['large_step_bias']
assert sum(g<0 for c,d,g in found)==test['negative_phase_gains']
assert sorted(flats)==[-153,27]
print('156 independently regenerated fields, 5 white stacks; all phase RMSE/P95/circular biases agree on 936 rows')
print('constant-field flat centers',sorted(flats),'narrow harmonic: losing centers',sum(g<0 for c,d,g in found),'large step biases',sum(abs(102-d)>=5 for c,d,g in found))
print('reference (center, estimate degrees, paired gain radians)',[t for t in found if t[0] in [-135,45]])
