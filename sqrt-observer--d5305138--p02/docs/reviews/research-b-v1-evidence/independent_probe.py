"""B-role independent exact and batch-conditioning probes; no production edits."""
import csv, gzip, json, os, platform, sys
from pathlib import Path
from fractions import Fraction
import numpy as np, scipy, mpmath as mp
from sqrt_observer.core import Tracker, METHODS
from sqrt_observer.reference import reference
from sqrt_observer.experiment import run_case, scenario
from sqrt_observer.study import decision
print(json.dumps({"python":sys.version,"numpy":np.__version__,"scipy":scipy.__version__,"mpmath":mp.__version__,"platform":platform.platform(),"OPENBLAS_NUM_THREADS":os.environ.get("OPENBLAS_NUM_THREADS")}))
# Exact static scalar posterior; zero-column G is a legitimate PSD process factor.
m=dict(x=[2.],F=[[1.]],H=[[1.]],L=[[2.]],G=[[]],V=[[3.]])
for method in METHODS:
 for dtype in ('float32','float64'):
  tracker=Tracker(m,method,dtype,[1.]); s=Fraction(0)
  for k,z in enumerate([1,2,3,4,5],1):
   s+=z; x,P,K,inn=tracker.step([z]); precision=Fraction(1,4)+Fraction(k,9); expected=[float((Fraction(2,4)+s/9)/precision),float(1/precision),float(Fraction(4,9+4*k))]
   for value,target in zip((x,P,K),expected): np.testing.assert_allclose(value,target,rtol=3e-6 if dtype=='float32' else 2e-14,atol=1e-15); assert value.dtype==np.dtype(dtype)
print('exact scalar posterior / empty rectangular process factor / dtype PASS')
# Independent 5-observation Gaussian conditioning from shared latent-factor maps.
model=dict(x=[.2,-.1,.4],F=[[1,.15,.02],[0,1,.03],[0,0,.98]],H=[[1,.2,-.3],[.1,.9,.2]],L=[[1,.2,0],[-.3,.7,.1],[.2,-.1,.4]],G=[[.03],[.02],[-.01]],V=[[.2,.04],[-.03,.15]])
z=np.array([[.3,-.4],[.6,.2],[.9,.3],[.7,.1],[1.,-.2]])
with mp.workdps(100):
 cv=lambda a:mp.matrix(np.asarray(a,float).tolist()); x,F,H,L,G,V=[cv(model[k]) for k in ('x','F','H','L','G','V')]; n=3; steps=5; q=1; sensor=2; total=n+steps*q+steps*sensor
 factors=mp.zeros(n,total); factors[:,0:n]=L; obsFactors=mp.zeros(steps*sensor,total); obsMean=mp.zeros(steps*sensor,1); mean=x.copy()
 for t in range(steps):
  mean=F*mean; factors=F*factors; factors[:,n+t*q:n+(t+1)*q]=G
  row=H*factors; row[:,n+steps*q+t*sensor:n+steps*q+(t+1)*sensor]=V
  obsFactors[t*sensor:(t+1)*sensor,:]=row; obsMean[t*sensor:(t+1)*sensor,:]=H*mean
 S=obsFactors*obsFactors.T; B=factors*obsFactors.T; batchGain=mp.matrix([list(mp.lu_solve(S,B[j,:].T)) for j in range(n)])
 batchMean=mean+batchGain*(cv(z.reshape(-1))-obsMean); batchP=factors*factors.T-batchGain*B.T
 expected=(np.array(list(batchMean),float),np.array(batchP.tolist(),float),np.array(batchGain[:,steps*sensor-sensor:steps*sensor].tolist(),float))
ref=reference(model,z)
for actual,target in zip(ref[-1],expected): np.testing.assert_allclose(actual,target,rtol=3e-14,atol=3e-15)
for method in METHODS:
 for dtype in ('float32','float64'):
  for scale in ([1,1,1],[1e4,1,1e-4]):
   rows,status=run_case(model,z,ref,method,dtype,scale); assert status['failure'] is None,status
   for name,target in zip(('x','P','K'),expected): np.testing.assert_allclose(rows[-1][name],target,rtol=2e-4 if dtype=='float32' else 3e-12,atol=3e-7 if dtype=='float32' else 3e-14)
print('independent 100-digit five-observation batch Gaussian conditioning PASS',json.dumps({'state':expected[0].tolist(),'covariance':expected[1].tolist(),'last_gain':expected[2].tolist()}))
# Rank-zero posterior with tiny nonzero measurement factor: failure is visible, without jitter.
m=dict(x=[0],F=[[1]],H=[[1]],L=[[0]],G=[[0]],V=[[1e-28]]); z0=[[0.]]; rr=reference(m,z0); failure={}
for method in METHODS:
 rows,status=run_case(m,z0,rr,method,'float32',[1]); failure[method]=status
 if method=='qr': assert status['failure'] is None; assert rows[0]['P']==[[0.0]]
 else: assert status['accepted']==0 and status['failure']['step']==1
print('documented precision-underflow boundary and failure prefix PASS',json.dumps(failure))
# Independently reconstruct aggregation from persisted full-matrix rows.
p=Path('docs/reviews/research-b-v1-evidence/study'); cases=json.loads((p/'cases.json').read_text()); original=json.loads(Path('evidence/study/cases.json').read_text()); actual=json.loads((p/'verdicts.json').read_text()); rows=list(csv.DictReader(gzip.open(p/'steps.csv.gz','rt'))); keys=('e','d','r','seed','dtype','coordinates','method'); grouped={}
for row in rows: grouped.setdefault(tuple(str(row[k]) for k in keys),[]).append(row)
assert len(cases)==288 and len(rows)==9090; assert actual==json.loads(Path('evidence/study/verdicts.json').read_text())
for c,o in zip(cases,original):
 assert {k:v for k,v in c.items() if k!='cpu_ns'}=={k:v for k,v in o.items() if k!='cpu_ns'}
 key=tuple(str(c[k]) for k in keys); trace=grouped.get(key,[]); assert len(trace)==c['accepted']
 for metric in ('state','cov','gain'):
  val=float(np.median([float(row[metric]) for row in trace])) if trace else None; assert val==c[metric]
 if c['failure']: assert c['failure']['step']==c['accepted']+1
for coord,metric,label in [('raw','cov','H1'),('normalized','state','H2')]:
 pairs={}
 for c in cases:
  if c['dtype']=='float32' and c['coordinates']==coord and c['e']>0 and c['d']==.001 and c['method'] in ('joseph','qr'): pairs.setdefault((c['e'],c['r'],c['seed']),{})[c['method']]=c
 ratios=[v['joseph'][metric]/v['qr'][metric] for v in pairs.values() if not v['qr']['failure'] and not v['joseph']['failure'] and v['qr'][metric]>0]; median=float(np.median(ratios)); assert median==actual[label]['descriptive_ratio']
 print(label,'independent ratios',ratios,'median',median)
# Normalized e labels are repeated computations, not distinct random samples.
unique={}
for c in cases:
 if c['coordinates']=='normalized':
  key=tuple(c[k] for k in ('d','r','seed','dtype','method')); v=tuple(c[k] for k in ('state','cov','gain','accepted','failure')); unique.setdefault(key,[]).append(v)
assert all(len(v)==3 and v[0]==v[1]==v[2] for v in unique.values())
# Synthetic failed designated pair must make inference inconclusive.
synthetic=[{'coordinates':'raw','dtype':'float32','e':4,'d':.001,'r':.1,'seed':17,'method':method,'failure':None if method=='qr' else {'step':1},'cov':1.} for method in ('qr','joseph')]
assert decision(synthetic,'raw','cov',10)['verdict']=='inconclusive'
print('persisted medians / failure-prefix accounting / repeated normalized conditions PASS',json.dumps(actual))
print('ALL INDEPENDENT PROBES PASSED')
