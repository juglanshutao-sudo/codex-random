from collections import defaultdict
from bisect import bisect_left,bisect_right
from pathlib import Path
import csv, hashlib, json, math, random
import numpy as np
p=Path('/tmp/fad-gamma/p02-rerun'); q=Path('evidence/study')
assert all((p/n.name).read_bytes()==n.read_bytes() for n in q.iterdir())
def get_seed(*args):
 return int(hashlib.sha256('|'.join(map(str,('window-gauge-v1',*args))).encode()).hexdigest()[:16],16)
def input_for(name,seed):
 rng=random.Random(get_seed('values',name,seed)); phase=random.Random(get_seed('shift-phase',seed)).randrange(74)
 if name=='tied':return [rng.randrange(8) for _ in range(8192)]
 if name=='gaussian':return [rng.gauss(0,1) for _ in range(8192)]
 baseline=lambda i:(i%301)/300 if name=='sawtooth' else ((i+phase)//37)%2
 return [baseline(i)+rng.gauss(0,.03) for i in range(8192)]
last=None; hist={}; n=0; vals=defaultdict(list)
for r in csv.DictReader((p/'trace.csv').open()):
 name,seed=r['workload'],int(r['seed'])
 if last!=(name,seed):
  data=input_for(name,seed);last=(name,seed);hist={}
 end,width,perc=map(int,(r['end'],r['width'],r['percent']))
 if (end,width) not in hist:hist[end,width]=sorted(data[end-width:end])
 ordered=hist[end,width];k=(perc*width+99)//100;assert float(r['exact'])==ordered[k-1]
 x=float(r['estimate']);first=bisect_left(ordered,x);last_index=bisect_right(ordered,x)
 assert first<last_index
 loss=max(first+1-k,k-last_index,0)/width
 assert loss==float(r['rank_error'])
 if r['budget']=='8' and name in ('sawtooth','switch37'):vals[name,seed,r['method']].append(loss)
 n+=1
pairs=np.array([[np.mean([np.mean(vals[w,seed,m]) for w in ('sawtooth','switch37')]) for m in ('stratified','pooled')] for seed in range(24)])
rng=random.Random(get_seed('bootstrap'))
i=np.array([[int(rng.random()*24) for _ in range(24)] for _ in range(4000)])
resampled=pairs[i].mean(axis=1)
print('reconstructed rows',n,'means',pairs.mean(axis=0),'ratio',pairs[:,0].mean()/pairs[:,1].mean(),'interval',np.quantile(resampled[:,0]/resampled[:,1],[.025,.975]))
