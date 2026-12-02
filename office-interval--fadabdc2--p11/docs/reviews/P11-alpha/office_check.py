import csv, datetime as dt, hashlib, io, json, sys, zipfile
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.special import expit
root=Path(sys.argv[1]); stored=json.loads((root/'evidence/original/report.json').read_text()); groups={'fit':[],'gap':[],'cal':[],'test':[]}
zpath=root/'data/occupancy.zip'
print('digest',hashlib.sha256(zpath.read_bytes()).hexdigest())
with zipfile.ZipFile(zpath) as z:
    for fn in z.namelist():
        reader=csv.reader(io.TextIOWrapper(z.open(fn))); next(reader)
        for rid,s,*f,y in reader:
            date=dt.datetime.fromisoformat(s); day=date.date()
            group='test' if date>=dt.datetime(2015,2,11) else 'cal' if day>=dt.date(2015,2,9) else 'gap' if day==dt.date(2015,2,8) else 'fit'
            groups[group].append((date,tuple(map(float,f)),int(y)))
for key,rows in groups.items():
    rows.sort()
    print(key,len(rows),rows[0][0],rows[-1][0], 'n occupied',sum(y for _,_,y in rows))
assert len(set(d for r in groups.values() for d,_,_ in r))==20560
def array(group):
    rows=groups[group]; return np.array([x for _,x,_ in rows]),np.array([y for _,_,y in rows])
def ridge(X,y):
    A=np.column_stack((X,np.ones(len(X))))
    reg=np.diag([1.]*(A.shape[1]-1)+[0.]); beta=np.zeros(A.shape[1])
    for k in range(50):
        pp=expit(A@beta); grad=A.T@(pp-y)+reg@beta
        H=(A.T*(pp*(1-pp)))@A+reg
        step=np.linalg.solve(H,grad); beta-=step
        if np.linalg.norm(step)<1e-11: break
    return lambda x:x@beta[:-1]+beta[-1]
x,y=array('fit'); xc,yc=array('cal'); xt,yt=array('test')
holdout_dates=[d for d,_,_ in groups['test']]
def scores(cols):
    m=x[:,cols].mean(axis=0); sd=x[:,cols].std(axis=0)
    linear=ridge((x[:,cols]-m)/sd,y)
    calibrate=ridge(linear((xc[:,cols]-m)/sd)[:,None],yc)
    return expit(calibrate(linear((xt[:,cols]-m)/sd)[:,None]))
def confusion(pred): return np.bincount(2*yt+pred,minlength=4).tolist()
def summary(label,p):
    counts=confusion(p>=.5); brier=np.mean((p-yt)**2)
    ref=stored[label]; assert counts==[ref[k] for k in ('tn','fp','fn','tp')]
    print(label,counts,'Brier',brier); return counts
p=scores(list(range(5))); lp=scores([2])
summary('all_sensors',p); summary('light_logistic',lp)
print('whole-test mean abs calibration gap across bins, weighted:',sum(abs(p[(p>=i/10)&(p<(i+1)/10)].sum()-yt[(p>=i/10)&(p<(i+1)/10)].sum()) for i in range(10))/len(p))
N0=(y==0).sum(); N1=len(y)-N0
def threshold_err(c):
    return (int(np.sum((x[:,2]<c)&(y==1)))*N0 + int(np.sum((x[:,2]>=c)&(y==0)))*N1,c)
_,cutoff=min(map(threshold_err,sorted(set(x[:,2]))+[float('inf')]))
print('light cutoff',cutoff,'held confusion',confusion(xt[:,2]>=cutoff))
dec=p>=.5; eps=[]; last_time=None
for i,d in enumerate(holdout_dates):
    if dec[i]==yt[i]: last_time=None; continue
    label='false_occupied' if dec[i] else 'missed_occupancy'
    if not last_time or (d-last_time).total_seconds()>90 or eps[-1][2]!=label: eps.append([d,d,label,0])
    eps[-1][1]=d; eps[-1][3]+=1; last_time=d
archived=[(dt.datetime.fromisoformat(x['start']),dt.datetime.fromisoformat(x['end']),x['type'],int(x['observations'])) for x in csv.DictReader(open(root/'evidence/original/episodes.csv'))]
assert archived==list(map(tuple,eps)); print('all episodes',len(eps),'total labels in episodes',sum(e[3] for e in eps),'longest',max(eps,key=lambda r:r[-1]))
