from pathlib import Path
import csv,gzip,sys,collections
import numpy as np
from scipy.stats import linregress,theilslopes
root=Path.cwd()
sys.path.insert(0,str(next(root.glob('clock*'))))
from clock_orchard import fit
d=next(root.glob('clock-*'))/'evidence'
g=collections.defaultdict(list)
with gzip.open(d/'anchors.csv.gz','rt') as f:
    for r in csv.DictReader(f): g[(r['seed'],r['condition'])].append((float(r['a_s']),float(r['observed_b_s']),int(r['delayed'])))
q,ytrue=np.array([(float(r['a_s']),float(r['true_b_s'])) for r in csv.DictReader((d/'queries.csv').open())]).T
mx=np.zeros(3); trials=0
for r in csv.DictReader((d/'trials.csv').open()):
    xs,ys,flags=np.array(g[(r['seed'],r['condition'])]).T
    assert set(xs).isdisjoint(set(q)) and sum(flags)=={'clean':0,'sparse':8,'majority':24}[r['condition']]
    mod=linregress(xs,ys) if r['method']=='ols' else theilslopes(ys,xs,method='joint')
    mae=np.mean(abs(mod.slope*q+mod.intercept-ytrue))*1000
    mx=np.maximum(mx,abs(np.array([mod.slope-float(r['slope']),mod.intercept-float(r['b_at_zero_s']),mae-float(r['mae_ms'])])))
    trials+=1
print('fits',trials,'max delta slope/intercept_s/MAE_ms',mx)
points=[(0,1e18),(1,1),(2,2),(3,3),(4,4)]
for rows in (points,points[1:]+points[:1]):
    print('first',rows[0], 'TS',fit(rows,'ts'),'pred(3.5)',fit(rows,'ts').predict(3.5),'SciPy',theilslopes(*np.array(rows).T[::-1],method='joint'))
