"""Independent multimage analytic variance and reduction from raw counts. argv[2] = replay dir."""
import csv
from itertools import combinations,product
from math import acos,hypot,pi,sqrt
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.stats import t

root, replay = map(Path,sys.argv[1:])
points=[(.02,.02),(.98,.98),(.02,.98),(.51,.48),(.70,.13)]
def pair_lens(radius,dist):
    if dist >= 2*radius:
        return 0.
    return 2*radius**2*acos(dist/(2*radius)) - .5*dist*sqrt((2*radius-dist)*(2*radius+dist))

with tempfile.TemporaryDirectory() as folder:
    fixture=Path(folder)/'corners.csv'
    fixture.write_text('x,y\n'+''.join(f'{x},{y}\n' for x,y in points))
    args=[sys.executable,'-B',str(root/'window_grain.py'),'inspect',str(fixture),'--radii','.15','.25','.45','.5',
          '--seed','671','--windows','262144']
    rows=list(csv.DictReader(subprocess.check_output(args,text=True).splitlines()))
    for row in rows:
        r=float(row['radius']); mu=len(points)*pi*r*r
        cross=sum(pair_lens(r,hypot(x-u+i,y-v+j)) for (x,y),(u,v) in combinations(points,2)
                  for i,j in product((-1,0,1),repeat=2))
        exact=mu+2*cross-mu*mu
        print(r,'reference mean/variance:',f'{mu:.9f}',f'{exact:.9f}', 'empirical:',row['mean'],row['sample_variance'],
              'variance difference:',f"{float(row['sample_variance'])-exact:.9f}")
table = list(csv.DictReader((replay/'comparisons.csv').open()))
primary=[z for z in table if 2 <= float(z['scale']) <= int(z['m'])/4]
maxerr=0; hits=0
for z in primary:
    with np.load(replay/f"counts_m{z['m']}.npz") as data:
        counts=data['counts']; levels=data['radii']; idx=list(levels).index(float(z['radius']))
    # Convert each batch's integer sums and square sums into the conditional variance.
    x=counts[:,:,0,:,:,idx].astype('int64'); W=x.shape[-1]; groups=len(x)
    vv=((x*x).sum(axis=-1)-x.sum(axis=-1)**2/W)/(W-1)
    delta=vv[:,1,:].mean(axis=1)-vv[:,0,:].mean(axis=1)
    upper=delta.mean() + t.isf(.05/len(primary),groups-1)*delta.std(ddof=1)/sqrt(groups)
    maxerr=max(maxerr,abs(upper-float(z['upper_joint'])))
    hits+=upper<0
print('Bounds recalculated from sum/square sums:',int(hits),len(primary),'max abs difference:',maxerr)
