"""Regenerate the 100 focal data matrices; score the chosen estimators in matrix space."""
import json,sys
from pathlib import Path
import numpy as np

folder=Path(sys.argv[1])
manifest=json.loads((folder/'manifest.json').read_text())
i=next(i for i,r in enumerate(manifest['cells']) if (r['law'],r['spectrum'],r['p'],r['n'])==('gaussian','spike',16,21))
p,n=16,21
diag=np.ones(p)
diag[0]=12
cov=np.diag(p*diag/diag.sum())
target_logdet=np.linalg.slogdet(cov)[1]
eye=np.eye(p)
with np.load(folder/'raw.npz') as arc:
    alpha=arc['alpha'][i].copy()
    grid=arc['grid'].copy()
    f0=arc['grid_fro']; s0=arc['grid_score']
    picked=f0.argmin(axis=2)
    hits=np.isinf(np.take_along_axis(s0,picked[:,:,None],axis=2)[:,:,0])
print('whole archive cells / datasets with infinite score at matrix minimum',np.any(hits,axis=1).sum(),hits.sum())
fp=[];sp=[];fc=[];sc=[]
for j in range(100):
    rng=np.random.default_rng(np.random.SeedSequence([manifest['seed'],0,2,p,n,j,0]))
    x=rng.standard_normal((n,p))@np.linalg.cholesky(cov).T
    s=x.T@x/n
    total=np.r_[alpha[j,3:5],grid]
    models=(1-total[:,None,None])*s+total[:,None,None]*s.trace()/p*eye
    f=np.sum((models-cov)**2,axis=(1,2))/np.sum(cov**2)
    s_loss=(np.linalg.slogdet(models)[1]-target_logdet+np.trace(np.linalg.solve(models,cov),axis1=1,axis2=2)-p)/(2*p)
    if np.sign(f[0]-f[1])*np.sign(s_loss[0]-s_loss[1])<0:
        fp.append(abs(f[0]-f[1]));sp.append(abs(s_loss[0]-s_loss[1]))
    fg,sg=f[2:],s_loss[2:]
    fc.append(fg[sg.argmin()]-min(fg))
    sc.append(sg[fg.argmin()]-min(sg))
print('focal OAS/CV flips / conditional matrix & score costs / score cost all reps',len(fp),np.mean(fp),np.mean(sp),sum(sp)/100)
print('grid matrix/score cost means, score cost empirical q50/q90',np.mean(fc),np.mean(sc),sorted(sc)[49],sorted(sc)[89])
assert len(fp)==71 and abs(np.mean(sp)-.02384)<5e-6 and abs(np.mean(sc)-.50322)<5e-6
assert hits.sum()==13 and np.any(hits,axis=1).sum()==3
