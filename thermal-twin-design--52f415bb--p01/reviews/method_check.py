"""Independent finite differences and nonlinear loss oracle. Run from project root."""
import csv
import itertools
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import differential_evolution

def mean(t,f,s,w): return w*np.exp(-t/f)+(1-w)*np.exp(-t/s)
def criterion(t,scenarios):
    vals=[]
    for f,s,w in scenarios:
        theta=np.array([np.log(f),np.log(s),w])
        def pred(v): return mean(t,*np.exp(v[:2]),v[2])
        unit=np.eye(3)*1e-5
        ju=np.transpose([(pred(theta+e)-pred(theta-e))/(2e-5) for e in unit])
        vals.extend(np.diag(np.linalg.inv(ju.T@ju))[:2])
    return max(vals)
def main():
    data=json.loads(Path('evidence/v1/design.json').read_text())
    for k,x in data['seconds'].items():
        t=np.array(x);assert len(set(x))==12 and t.min()>=.05 and t.max()<=20 and min(np.diff(t))>=.0005
        print(k,criterion(t,data['envelope']))
        assert np.isclose(criterion(t,data['envelope']),data['worst_local_variance_per_unit_noise'][k],rtol=1e-7)
    rows=list(csv.DictReader(open('evidence/v1/trials.csv')))
    summary=list(csv.DictReader(open('evidence/v1/summary.csv')))
    for s in summary:
        grp=[x for x in rows if x['case']==s['case'] and x['method']==s['method']]
        loss=[max(abs(np.log(float(x['fast'])/float(x['truth_fast']))),abs(np.log(float(x['slow'])/float(x['truth_slow'])))) for x in grp]
        assert np.isclose(np.mean(loss),float(s['loss']))
        assert np.isclose(np.mean(np.array(loss)<=np.log(1.25)),float(s['recovered']))
    print('all loss and recovery summaries=',len(summary),'raw=',len(rows))
    rr=list(csv.DictReader(open('evidence/v1/example.csv')));t=np.array([float(r['time']) for r in rr]);y=np.array([float(r['value']) for r in rr])
    r=json.loads(subprocess.check_output([sys.executable,'-B','study.py','fit','evidence/v1/example.csv','--sigma','.012']))
    def ms(v):
        a,b=np.exp(v)
        aa=np.exp(-t/a);bb=np.exp(-t/b); diff=aa-bb
        w=np.clip(np.dot(y-bb,diff)/np.dot(diff,diff),0,1) if np.any(diff) else .5
        return np.sum((y-(bb+diff*w))**2)
    bounds=[(np.log(.25),np.log(24))]*2
    r2=differential_evolution(ms,bounds,seed=72540,tol=1e-12,popsize=24)
    print('grid+LS RSS=',r['rss'],'differential evolution RSS=',r2.fun,'sorted taus=',np.sort(np.exp(r2.x)))
    assert abs(r2.fun-r['rss'])<1e-10
    cmd=[sys.executable,'-B','study.py','design','--budget','12','--fast','1','--ratios','1.0001','--weights','.5']
    result=subprocess.run(cmd,text=True,capture_output=True)
    print('near coincident design:',result.returncode,(result.stderr.strip() or result.stdout.strip())[:500])
if __name__=='__main__':main()
