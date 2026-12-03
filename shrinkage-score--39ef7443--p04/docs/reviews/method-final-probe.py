"""Independent final method checks. Run from the project directory."""
import csv
import json
from pathlib import Path
import sys
import tempfile
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from study import do_run,summarize
from shrinkage import GRID, data_seed, draw, fit_sample, risk
with tempfile.TemporaryDirectory() as p:
    out=Path(p)
    do_run(out,[('gaussian','spike',16,21,.75)],4,394404)
    original={p.name:p.read_bytes() for p in out.glob('*.csv')}
    m=out/'manifest.json'
    m.write_text(json.dumps(json.loads(m.read_text()),sort_keys=True))
    summarize(out)
    assert {p.name:p.read_bytes() for p in out.glob('*.csv')}==original
print("archive field order, identical CSVs",len(original))
from shrinkage import population
for filename,step in [('gaussian_sphere.csv',.05),('fine_grid.csv',.001)]:
    with open('evidence/v2/'+filename) as src:
        stored=list(csv.DictReader(src))
    intensities=np.linspace(0,1,round(1/step)+1)
    gap_count=0
    for v in stored:
        law,spec=v['law'],v['spectrum']
        p,n,rep,seed=(int(v[k]) for k in ('p','n','rep','seed'))
        cov=population(p,spec)
        x=draw(data_seed(seed,law,spec,p,n,rep),n,np.linalg.cholesky(cov),law)
        eig,Q=np.linalg.eigh(x.T@x/n)
        vals=(1-intensities[:,None])*eig+intensities[:,None]*np.mean(eig)
        diagonal=np.diag(Q.T@cov@Q)
        fro=(np.sum(vals**2-2*vals*diagonal,axis=1)+np.sum(cov**2))/np.sum(cov**2)
        scr=(np.sum(np.log(vals)+diagonal/vals-1,axis=1)-np.linalg.slogdet(cov)[1])/(2*p)
        af,ap=intensities[fro.argmin()],intensities[scr.argmin()]
        assert abs(af-float(v['fro_alpha']))<1e-10 and abs(ap-float(v['score_alpha']))<1e-10
        gap_count += abs(af-ap)>=.1-1e-9
    print("independent covariance eigensolver",filename,len(stored),"gap >= .1:",gap_count)
m=json.loads(Path('evidence/v1/manifest.json').read_text())
a=np.load('evidence/v1/raw.npz')
b=np.load('evidence/v3/grid_cost.npz')
i=next(i for i,c in enumerate(m['cells']) if (c['law'],c['spectrum'],c['p'],c['n'])==('gaussian','spike',16,21))
f,s=a['fro'],a['score']
G,H=a['grid_fro'],a['grid_score']
for j,c in enumerate(m['cells']):
    for k in range(100):
        im=int(np.argmin(G[j,k]));ip=int(np.argmin(H[j,k]))
        assert b['matrix_cost'][j,k]==G[j,k,ip]-G[j,k,im]
        assert b['score_cost'][j,k]==H[j,k,im]-H[j,k,ip]
assert np.isinf(a['cv'][i,:,0]).sum()==100 and np.isfinite(s[i,:,0]).sum()==100
assert np.isinf(b['score_cost']).sum()==13
fx=f[i,:,3]-f[i,:,4];sy=s[i,:,3]-s[i,:,4];flip=fx*sy<0
print("8400 oracle regrets checked; infinite scores",np.isinf(b['score_cost']).sum())
print("focal CV/OAS flips and conditional/unconditional predictive costs",flip.sum(),np.mean(abs(sy[flip])),np.sum(abs(sy[flip]))/len(flip))

# Radial perturbation for the t6 matrix-cost mean interval.
X=draw(data_seed(394404,'t6','sphere',16,8,0),8,np.eye(16),'t6')
for t in (10,100,1000):
    y=X.copy();y[0]*=t
    fro,score=risk(fit_sample(y),GRID,np.eye(16))
    j,k=fro.argmin(),score.argmin()
    print("row radius multiplier, matrix/predictive alpha, cost divided by t^4",t,GRID[j],GRID[k],(fro[k]-fro[j])/t**4)
with open('evidence/v3/grid_cost.csv') as io:
    c=next(r for r in csv.DictReader(io) if (r['law'],r['spectrum'],r['p'],r['n'],r['cost'])==('t6','sphere','16','8','matrix_at_score_optimum'))
    print("published t6 mean interval",repr(c['mean_low']),repr(c['mean_high']))
