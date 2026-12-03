"""Run under Python, with cwd set to the pinned project snapshot."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
from scipy.stats import f, t, qmc, chi2
from scipy.special import ndtri

def maxstat(a,b,lo,hi):
    if lo==-np.inf and hi==np.inf: return np.hypot(a,b)
    def endpoint(z):
        if np.isinf(z): return abs(b)
        return abs(a+b*z)/np.hypot(1,z)
    with np.errstate(divide='ignore',invalid='ignore'):
        stationary=b/a
    return np.where((lo<=stationary)&(stationary<=hi),np.hypot(a,b),np.maximum(endpoint(lo),endpoint(hi)))

dom={'point':(0,0),'line':(-np.inf,np.inf),'asymmetric':(-.5,2),'right_ray':(1,np.inf),
     **{'radius_'+str(r):(-r,r) for r in (.25,1,4)}}
with TemporaryDirectory() as tmp:
    subprocess.run([sys.executable,'-B','calibration_study.py',tmp],check=True)
    for name in ['limits.csv','paired.csv']:
        assert (Path(tmp)/name).read_bytes()==(Path('evidence/v3')/name).read_bytes()
    print('calibration_study regenerated both frozen CSV files byte for byte.')
    rows=list(csv.DictReader((Path(tmp)/'paired.csv').open()))
    main=[r for r in rows if (r['n'],r['layout'],r['law'],r['level'])==('12','even','gaussian','0.95')]
    cases=0
    for row in rows:
        df=int(row['n'])-2; conf=float(row['level']); alpha=1-conf
        tstar=t.ppf(1-alpha/2,df); wstar=np.sqrt(2*f.ppf(conf,2,df))
        with np.load('evidence/v1/'+row['source']+'.npz') as archive: a,b,s=archive['stats'].T
        z=maxstat(a,b,*dom[row['domain']])
        for label,c in [('t',tstar),('WH',wstar),('restricted',float(row['restricted_critical']))]:
            assert np.count_nonzero(z<=c)==int(row[label+'_hits']),row
        cases+=1
    print('Independent Cartesian extrema replayed all',cases,'rows x 3 integer hit counts.')
    for domain in ('radius_1','asymmetric','right_ray','line'):
        group=[r for r in main if r['domain']==domain]
        print(domain,'k',group[0]['restricted_critical'],'hits',sum(int(r['restricted_hits']) for r in group),'of 16000')

design='--design='+','.join(['-1']*6+['1']*6)
run=json.loads(subprocess.check_output([sys.executable,'-B','run.py',design,'--interval','-1','1','--seed','95729','--reps','200']))
k=run['domains'][1]['restricted_critical']; assert abs(k-2.7454382904)<1e-10
wh=np.sqrt(2*f.ppf(.95,2,10)); point=t.ppf(.975,10); assert abs(f.cdf(point**2/2,2,10)-run['domains'][-1]['t_exact'])<1e-12
print('Scipy t/F point, whole, whole t coverage, finite/whole ratio:',point,wh,f.cdf(point**2/2,2,10),k/wh)

# Generate the Gaussian Studentized two-coefficient vector from the independent
# N(0,1), N(0,1), chi-square(10) variables directly. No fitted project statistics
# are used. Four independent Sobol scrambles permit a check on integration error.
for label in ('radius_1','asymmetric','right_ray','line'):
    r=next(r for r in main if r['domain']==label); critical=float(r['restricted_critical'])
    rates=[]
    for seed in (983,984,985,986):
        u=qmc.Sobol(3,scramble=True,seed=seed).random_base2(18)
        scale=np.sqrt(chi2.ppf(u[:,2],10)/10)
        a,b=(ndtri(u[:,:2])/scale[:,None]).T
        rates.append(np.mean(maxstat(a,b,*dom[label])<=critical))
    assert abs(np.mean(rates)-.95)<.0003
    print('Independent Sobol integration',label,'N=4*262144',np.mean(rates),'scrambles',[round(float(y),7) for y in rates])
