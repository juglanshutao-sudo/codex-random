import csv,gzip,json,sys,itertools,math,statistics,bisect
from pathlib import Path
from collections import defaultdict
from fractions import Fraction
import numpy as np
root=Path(sys.argv[1]).resolve()
e=root/'evidence'
def load(name):
    path=e/name
    with (gzip.open(path,'rt') if name.endswith('.gz') else path.open()) as f: yield from csv.DictReader(f)
cfg=json.loads((root/'config.json').read_text())
reg={r['name']:r for r in cfg['regimes']}
seen={}
kal={}
error=0
for r in load('inputs.csv.gz'):
    path=(r['regime'],int(r['path'])); time=int(r['step'])
    m,v=seen.get(path,(cfg['mean'],cfg['prior_sd']**2))
    m=cfg['phi']*m+(1-cfg['phi'])*cfg['mean']
    v=cfg['phi']**2*v+reg[path[0]]['q']**2
    y=r['observation_C']
    assert (not y)==(path[0]=='dropout' and 17<=time<=28)
    if y:
        rr=reg[path[0]]['r']**2
        postvar=1/(1/v+1/rr)
        m=(m/v+float(y)/rr)*postvar
        v=postvar
    seen[path]=(m,v)
    error=max(error,abs(float(r['kalman_C'])-m),abs(float(r['posterior_variance_C2'])-v))
    kal[path+(time,)]=m
assert len(kal)==6912 and error<1e-12
losses=defaultdict(list); firststep=defaultdict(list); cnt=0
for r in load('estimates.csv.gz'):
    cnt+=1
    regname,n,p,t=r['regime'],int(r['n']),int(r['path']),int(r['step'])
    x=float(r['estimate_C'])
    if t==1: firststep[regname,n,p].append(x)
    if regname=='precise' and n==16 and (r['order'],r['method']) in [('sorted','stratified'),('native','multinomial')]:
        losses[r['order'],p].append((x-kal[regname,p,t])**2)
assert all(len(v)==6 and max(v)==min(v) for v in firststep.values())
d=np.array([statistics.mean(losses['sorted',p])-statistics.mean(losses['native',p]) for p in range(48)])
r=next(r for r in load('contrasts.csv') if r['preregistered']=='1')
ix=np.random.Generator(np.random.PCG64(np.random.SeedSequence([20261201,401,1,16]))).integers(48,size=(2000,48))
lo,hi=np.percentile(d[ix].mean(axis=1),[2.5,97.5])
np.testing.assert_allclose([d.mean(),lo,hi],[float(r[k]) for k in ('delta_mse_C2','low95_C2','high95_C2')],atol=1e-14)
print('Gaussian reference states:',len(kal),'max error:',error,'estimates',cnt,'time-1 coupling cells',len(firststep))
print('Primary paired MSE difference, lower and upper:',d.mean(),lo,hi)
sys.path.insert(0,str(root))
from resampling import ancestor_indices
n=4; u=np.nextafter(1.,0.); exact=[int((Fraction(j)+Fraction.from_float(float(u)))) for j in range(n)]
for method in ('stratified','systematic'):
    result=ancestor_indices(np.ones(n),np.full(n,u),method).tolist()
    print(method,'uniform endpoint',result,'exact',exact)
