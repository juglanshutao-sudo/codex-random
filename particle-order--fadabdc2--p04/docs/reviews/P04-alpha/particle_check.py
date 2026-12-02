import csv, gzip, sys, random, statistics
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
root=Path(sys.argv[1]).resolve(); sys.path.insert(0,str(root))
from resampling import ancestor_indices
def rows(name):
    p=root/'evidence'/name
    with (gzip.open if name.endswith('.gz') else open)(p,'rt') as stream: yield from csv.DictReader(stream)
for n in (16,64,256):
    v=np.tile([19.,23.],n//2); w=np.tile([.5,1.5],n//2)/n
    for u in (.25,.75,.5-2**-53):
        idx=ancestor_indices(w,np.full(n,u),'systematic'); print('phase',n,u,'cool',sum(v[idx]==19.),'mean',float(np.mean(v[idx])))
for method in ('stratified','systematic'):
    print('uniform',method,ancestor_indices(np.ones(4),np.full(4,np.nextafter(1.,0.)),method).tolist())
fix=defaultdict(list)
for r in rows('fixture_runs.csv.gz'): fix[int(r['n']),r['order'],r['method']].append(float(r['estimate_C']))
for n in (16,64,256):
    for order in ('alternating','sorted'):
        for method in ('systematic','stratified','multinomial'):
            obs=fix[n,order,method]
            theory=3/n if method=='multinomial' else (0 if order=='sorted' else (1 if method=='systematic' else 2/n))
            loss=[(x-22)**2 for x in obs]
            assert abs(statistics.mean(loss)-theory)<=max(1e-12,5*statistics.stdev(loss)/len(loss)**.5)
            if method=='systematic': print('observed phase means',n,order,dict(Counter(obs)))
obs={(r['regime'],int(r['path']),int(r['step'])):r for r in rows('inputs.csv.gz')}
maxerr=0
for reg,(q,r) in {'quiet':(.15,.8),'precise':(.55,.20),'dropout':(.35,.50)}.items():
    for p in range(48):
        var=.25; mean=0.
        for t in range(1,49):
            row=obs[reg,p,t]; var=.81*var+q*q; mean=.9*mean
            if row['observation_C']:
                postvar=1/(1/var+1/r**2)
                mean=postvar*(mean/var+(float(row['observation_C'])-20)/r**2); var=postvar
            maxerr=max(maxerr,abs(20+mean-float(row['kalman_C'])),abs(var-float(row['posterior_variance_C2'])))
print('144 path reference max absolute deviation',maxerr)
loss=defaultdict(list); first=defaultdict(list)
for r in rows('estimates.csv.gz'):
    if r['regime']=='precise' and r['n']=='16' and (r['method'],r['order']) in [('multinomial','native'),('stratified','sorted')]:
        p,t=int(r['path']),int(r['step']); m=float(obs['precise',p,t]['kalman_C'])
        err=(float(r['estimate_C'])-m)**2; loss[p,r['method']].append(err)
        if t==1: first[p].append(err)
a=[statistics.mean(loss[p,'stratified'])-statistics.mean(loss[p,'multinomial']) for p in range(48)]
gen=random.Random(442488)
boots=sorted(statistics.mean(gen.choices(a,k=48)) for _ in range(20000))
print('48 trajectory primary mean & fresh bootstrap',statistics.mean(a),boots[499],boots[19499],'lower',sum(x<0 for x in a),'first-step equal',sum(v[0]==v[1] for v in first.values()))
