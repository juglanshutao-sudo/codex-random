"""A review: block observation conditioning, independent exact lift and metrics.
Run OPENBLAS_NUM_THREADS=1 python docs/reviews/research-a-v3/independent.py
"""
from pathlib import Path
import sys,json,csv,hashlib,gzip
from fractions import Fraction
from collections import defaultdict
import numpy as np
import mpmath as mp
root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root));out=Path(__file__).parent
from sqrt_observer.core import Tracker
from sqrt_observer.attribution import posterior,physical,represented

def M(a):
 a=np.asarray(a,dtype=float)
 if a.ndim==1:a=a[:,None]
 def val(v):
  n,d=float(v).as_integer_ratio();return mp.mpf(n)/d
 return mp.matrix([[val(v) for v in row] for row in a])

def parameters(model,t=None):
 if t is None:
  x,F,H,L,G,V=[M(model[k]) for k in ('x','F','H','L','G','V')]
  return x,F,H,L*L.T,G*G.T,V*V.T
 D=mp.diag([M(t.scale)[j] for j in range(len(t.scale))]);U=D**-1
 P=M(t.C);P=P*P.T if t.method=='qr' else P
 return U*M(t.x),U*M(t.F)*D,M(t.H)*D,U*P*U,U*M(t.G)*M(t.G).T*U,M(t.V)*M(t.V).T

def block_condition(p,z):
 # Build unconditioned Cov(x_i,x_j); condition only once on the entire observation block.
 x,F,H,P,Q,R=p;n=len(z);m=H.rows
 powers=[mp.eye(F.rows)]
 for i in range(n):powers.append(powers[-1]*F)
 mu=[powers[i+1]*x for i in range(n)]
 C=[]
 for i in range(n):C.append(powers[i+1]*P*powers[i+1].T+sum((powers[k]*Q*powers[k].T for k in range(i+1)),mp.zeros(F.rows)))
 def cross(i,j):return C[i]*powers[j-i].T if i<=j else powers[i-j]*C[j]
 S=mp.zeros(n*m);Z=mp.zeros(n*m,1);B=mp.zeros(F.rows,n*m)
 for i in range(n):
  Z[i*m:(i+1)*m,0]=M(z[i])-H*mu[i]
  B[:,i*m:(i+1)*m]=cross(n-1,i)*H.T
  for j in range(n):S[i*m:(i+1)*m,j*m:(j+1)*m]=H*cross(i,j)*H.T+(R if i==j else mp.zeros(m))
 W=mp.matrix([list(mp.lu_solve(S,B[j,:].T)) for j in range(F.rows)])
 return mu[-1]+W*Z,C[-1]-W*B.T,W[:,(n-1)*m:n*m]
inputs=json.loads((root/'evidence/attribution/inputs.json').read_text())
checks=[]
selection=[('near-r0.001-e4','qr','float32'),('near-r0.001-e4','joseph','float32'),('near-r0.001-e4','qr','float64'),('near-r0.001-e4','joseph','float64'),('common-dyadic','qr','float32'),('common-dyadic','joseph','float32'),('singular-prior','qr','float32')]
for label,method,dtype in selection:
 v=inputs[label];model=v['model'];z=np.asarray(v['z']);t=Tracker(model,method,dtype,v['scale'])
 for source in ('desired','represented'):
  obs=z if source=='desired' else z.astype(dtype)
  with mp.workdps(90):ref=list(posterior(physical(model) if source=='desired' else represented(t),obs))
  for n in (1,4,16):
   with mp.workdps(110):
    ans=block_condition(parameters(model,None if source=='desired' else t),obs[:n])
    errors=[float(mp.norm(a-b)/max(mp.norm(a),mp.mpf('1e-30'))) for a,b in zip(ans,ref[n-1])]
   checks.append({'case':label,'method':method,'dtype':dtype,'source':source,'step':n,'relative_state_cov_gain_difference':errors})
manifest=json.loads((out/'source-manifest.json').read_text())
mismatches=[f['path'] for f in manifest['files'] if hashlib.sha256((root/f['path']).read_bytes()).hexdigest()!=f['sha256']]
cases=json.loads((root/'evidence/attribution/cases.json').read_text());data=list(csv.DictReader((root/'evidence/attribution/attribution.csv').open()))
invalid=[]
for c in cases:
 if c['initial_psd']['valid']:continue
 C=c['stored']['C'];a,b,d=map(Fraction.from_float,[float(C[0][0]),float(C[0][1]),float(C[1][1])]);det=a*d-b*b
 r=[r for r in data if all(r[k]==c[k] for k in ('case','method','dtype'))]
 invalid.append({'case':c['case'],'method':c['method'],'dtype':c['dtype'],'exact_det':str(det),'accepted':c['accepted'],'rows':len(r),'attribution_all_suppressed':all(r['input']==r['arithmetic']==r['cosine']==r['closure']=='' for r in r)})
replay={p.name:p.read_bytes()==(root/'evidence/attribution'/p.name).read_bytes() for p in (out/'replay').iterdir()}
# Independently recompute all dominance groups and highlighted medians from raw CSV.
dom=[]
for c in cases:
 for metric in ('state','cov','gain'):
  subset=[r for r in data if all(r[k]==c[k] for k in ('case','method','dtype')) and r['metric']==metric and r['input']!='']
  dom.append(dict(case=c['case'],method=c['method'],dtype=c['dtype'],metric=metric,arithmetic_larger=sum(float(r['arithmetic'])>float(r['input']) for r in subset),equal=sum(float(r['arithmetic'])==float(r['input']) for r in subset),paired=len(subset)))
medians=[]
for label in ('near-r0.001-e4','common-dyadic'):
 for method in ('qr','joseph'):
  sub=[r for r in data if r['case']==label and r['method']==method and r['dtype']=='float32' and r['metric']=='cov']
  medians.append({'case':label,'method':method,**{k:float(np.median([float(r[k]) for r in sub])) for k in ('total','input','arithmetic')}})
# Recompute original hypothesis ratios directly from step CSV, rather than summary decision().
groups=defaultdict(list)
with gzip.open(root/'evidence/study/steps.csv.gz','rt') as f:
 for r in csv.DictReader(f):
  if r['dtype']=='float32' and float(r['e'])>0 and float(r['d'])==.001 and r['method'] in ('qr','joseph'):
   key=(r['coordinates'],r['e'],r['r'],r['seed'],r['method']);groups[key].append(r)
legacy={}
for coord,metric in [('raw','cov'),('normalized','state')]:
 ratios=[]
 for key,values in groups.items():
  if key[0]==coord and key[-1]=='qr':
   j=groups[key[:-1]+('joseph',)];ratios.append(float(np.median([float(r[metric]) for r in j])/np.median([float(r[metric]) for r in values])))
 legacy[coord]={'pairs':len(ratios),'median_ratio':float(np.median(ratios))}
result={'reviewer':'/root/research_a','source_mismatches':mismatches,'reference_checks':checks,'maximum_reference_relative_difference':max(max(x['relative_state_cov_gain_difference']) for x in checks),'invalid_priors':invalid,'fresh_full_replay_byte_identical':replay,'dominance_recomputed_identical':dom==json.loads((root/'evidence/attribution/dominance.json').read_text()),'raw_medians':medians,'legacy_recomputed':legacy}
(out/'independent-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
assert not mismatches
assert result['maximum_reference_relative_difference']<1e-75
assert all(replay.values())
assert result['dominance_recomputed_identical']
assert all(v['attribution_all_suppressed'] for v in invalid)
