import csv,gzip,math,random,sys,itertools,bisect,statistics
from fractions import Fraction as Q
from pathlib import Path
from collections import defaultdict
import numpy as np
p=Path(sys.argv[1]).resolve();sys.path.insert(0,str(p))
from resampling import ancestor_indices
rng=random.Random(120239); count=0
for _ in range(330):
 n=rng.randrange(2,26)
 # Include zeros, subnormal weights, huge weights and exact binary thresholds.
 weights=[rng.choice([0.,2.**(-1074),float(rng.randrange(1,20)),1e260,2.**(-60),rng.random()]) for _ in range(n)]
 weights[0]=max(weights[0],1.)
 cuts=list(itertools.accumulate(map(Q,weights))); total=cuts[-1]
 vals=[rng.choice([0.,np.nextafter(1.,0.),.5,np.nextafter(.5,0.),rng.random()]) for _ in range(n)]
 for m in ('multinomial','systematic','stratified'):
    if m=='multinomial': u=sorted(map(Q,vals))
    else: u=[(i+Q(vals[0 if m=='systematic' else i]))/n for i in range(n)]
    expected=[bisect.bisect_right(cuts,t*total) for t in u]
    assert ancestor_indices(weights,vals,m).tolist()==expected
    count+=n
def read(name):
 path=p/'evidence'/name
 with (gzip.open(path,'rt') if name.endswith('.gz') else path.open()) as f: yield from csv.DictReader(f)
# Per-trial paired rotations share the SAME child shocks after propagation.
fc=defaultdict(dict)
for r in read('stress_forecasts.csv.gz'):
 k=int(r['n']),r['method'],int(r['h']),int(r['rep']),r['q']
 fc[k][r['layout']]=float(r['error_C'])
mx=0.
for (n,m,h,rep,q),vals in fc.items():
 initial=fc[n,m,0,rep,'0.0']
 for k,v in vals.items(): mx=max(mx,abs(v-vals['sorted']-0.9**h*(initial[k]-initial['sorted'])))
assert mx<5e-13
obs=defaultdict(dict)
for r in read('stress_updates.csv.gz'):
 if r['method']=='systematic' and r['layout'] in ['0.5','1.0']:
    obs[r['n'],r['r'],r['y'],r['layout']][int(r['rep'])]=float(r['error_C'])
for r in read('stress_phase_contrasts.csv'):
 key=(r['n'],r['r'],r['y']);a=obs[key+('1.0',)];b=obs[key+('0.5',)]
 d=[a[i]**2-b[i]**2 for i in range(512)]
 mu=statistics.mean(d);se=statistics.stdev(d)/math.sqrt(512)
 for name,v in zip(['delta_mse_C2','paired_mcse_C2','low95_C2','high95_C2'],[mu,se,mu-1.96*se,mu+1.96*se]):
    assert math.isclose(float(r[name]),v,abs_tol=1e-13)
print('exact ancestor indices',count,'paired forecast cancellation max',mx,'all 12 same-trial contrast intervals matched')
