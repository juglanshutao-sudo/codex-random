import csv,itertools,math
from pathlib import Path
import numpy as np
root=Path.cwd()
def read(p):
    return list(csv.DictReader(p.open()))
r = {int(d['temp_c']):float(d['printed_resistance'].rstrip('K'))*(1000 if d['printed_resistance'].endswith('K') else 1) for d in read(root/'data/omega44006.csv')}
layouts=[(-20,40,100),(0,40,80),(30,40,50)]
points={ (d['layout'],d['model'],int(d['temp_c'])):d for d in read(root/'evidence/v1/default/points.csv')}
hold=sorted(set(r)-set().union(*layouts))
worst=0.
def cols(x,model):
    return np.stack([np.ones_like(x), x] + ([x**3] if model=='sh' else []),axis=-1)
for d,model in itertools.product(layouts,['sh','beta']):
    anchors=d if model=='sh' else d[::2]
    cal=np.array([r[t] for t in anchors])
    target=1/(np.array(anchors)+273.15)
    holds=np.array(hold)
    labels=','.join(map(str,d))
    x=np.array([r[t] for t in hold])
    bucket={}
    for case,noise_cal,noise_read in [('nominal',False,False),('cal',True,False),('read',False,True),('joint',True,True)]:
        all_err=[]
        for s in itertools.product((-.001,.001) if noise_cal else (0,),repeat=len(target)):
            co=np.linalg.solve(cols(np.log(cal*(1+np.array(s))),model),target)
            for eta in ((-.001,.001) if noise_read else (0,)):
                e=1/(cols(np.log(x*(1+eta)),model)@co)-273.15-holds
                all_err.append(e)
        for j,t in enumerate(hold):
            p=points[labels,model,t]; errors=np.array(all_err)[:,j]
            expected=['nominal_error_c'] if case=='nominal' else [case+'_lo_c',case+'_hi_c']
            for k,z in zip(expected,[errors.min(),errors.max()]):worst=max(worst,abs(z-float(p[k])))
        if case in ('nominal','joint'):bucket[case]=np.max(abs(np.array(all_err)))
    print(d,model,*[round(z,6) for z in bucket.values()])
print('max_delta',worst)
assert worst<1e-8
