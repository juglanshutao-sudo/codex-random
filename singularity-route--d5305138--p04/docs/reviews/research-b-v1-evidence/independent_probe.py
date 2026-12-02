"""Independent B-role IK arithmetic, bounds, tuning and boundary checks."""
import csv,hashlib,json,platform,sys
from pathlib import Path
import numpy as np, mpmath as mp
from singularity_route.model import fk,jacobian
from singularity_route.control import Arm,track,metrics,METHODS
from singularity_route.study import matrix
print(json.dumps({'python':sys.version,'numpy':np.__version__,'mpmath':mp.__version__,'platform':platform.platform()}))
# Complex-step differentiation using an independently written sum of rotations.
def direct(l,q):
 return np.array([sum(l[j]*np.cos(sum(q[:j+1])) for j in range(3)),sum(l[j]*np.sin(sum(q[:j+1])) for j in range(3))])
l=np.array([.5,.3,.2])
for q in ([0,0,0],[.2,-.4,.7],[-1.2,.9,.4]):
 q=np.array(q,float);Jc=np.column_stack([np.imag(direct(l,q+1e-25j*np.eye(3)[k]))/1e-25 for k in range(3)]);np.testing.assert_allclose(jacobian(l,q),Jc,atol=2e-15);np.testing.assert_allclose(fk(l,q),direct(l,q),atol=2e-15)
print('independent complex-step FK/Jacobian PASS')
# Independent high-precision regularized objective; all methods use the same constrained step.
a=Arm(l,[.2,-.4,.7],[-3]*3,[3]*3,[100]*3,.02);start=direct(l,a.q0);request=np.array([.04,-.02]);J=jacobian(l,a.q0);s=np.linalg.svd(J,compute_uv=False)
mp.mp.dps=60;JM=mp.matrix(J.tolist());vv=mp.matrix(request.tolist());checks=[]
for method,amplitude,threshold in [('pinv',0,.14),('fixed-dls',.08,.14),('adaptive-dls',.08,.4)]:
 lam=0 if method=='pinv' else amplitude*(max(0,1-(s[-1]/threshold)**2) if method=='adaptive-dls' else 1)
 expected=JM.T*mp.lu_solve(JM*JM.T,vv) if lam==0 else mp.lu_solve(JM.T*JM+mp.mpf(float(lam))**2*mp.eye(3),JM.T*vv)
 row=track(a,[start,start+a.dt*request],method,amplitude,threshold)[0];actual=np.array([row[f'cmd{k}'] for k in (1,2,3)]);np.testing.assert_allclose(actual,np.array(list(expected),float),rtol=2e-12,atol=5e-14);checks.append({'method':method,'lambda':lam,'command':actual.tolist()})
print('60-digit independent regularized/minimum-norm solution PASS',json.dumps(checks))
# Length unit invariance includes the damping and threshold units m/rad.
path=np.array([start,start+[.002,-.001],start+[.001,.001],start]);a=Arm(l,[.2,-.4,.7],[-3]*3,[3]*3,[2]*3,.02);scaled=Arm(1000*l,a.q0,a.lower,a.upper,a.speed,a.dt)
for method in METHODS:
 r1=track(a,path,method,.075,.14);r2=track(scaled,path*1000,method,75,140)
 for x,y in zip(r1,r2):
  for prefix in ('q','cmd','vel','acc'):np.testing.assert_allclose([x[f'{prefix}{k}'] for k in (1,2,3)],[y[f'{prefix}{k}'] for k in (1,2,3)],rtol=2e-11,atol=2e-11)
  for k in ('error_m','linear_residual_mps','integration_residual_m','distance_m','reference_distance_m','damping','sigma_min'):np.testing.assert_allclose(1000*x[k],y[k],rtol=2e-10,atol=2e-12)
print('metres-to-millimetres invariance including damping units PASS')
# Radial reachable target at exact straight posture: J has a zero radial row.
stuck=Arm(l,[0,0,0],[-np.pi]*3,[np.pi]*3,[2]*3,.05);radial=np.column_stack((np.r_[1.,np.full(20,.95)],np.zeros(21)));alpha=np.arccos(.95);alternative=[-alpha,2*alpha,0];np.testing.assert_allclose(direct(l,alternative),[.95,0],atol=2e-15);boundary={}
for method in METHODS:
 rows=track(stuck,radial,method);assert all(all(row[f'vel{k}']==0 for k in (1,2,3)) for row in rows);assert all(row['sigma_min']==0 for row in rows);assert all(abs(row['error_m']-.05)<1e-14 for row in rows);boundary[method]=metrics(rows)
print('exact-singularity reachable-target stagnation REPRODUCED',json.dumps({'target':[.95,0],'feasible_joint_solution':alternative,'metrics':boundary}))
# Independent bounds and SVD workload on the full held-out matrix.
chosen=json.loads(Path('docs/reviews/research-b-v1-evidence/study/selected.json').read_text());region={};svd_counts={};saved=np.linalg.svd
for meta,(arm,path,noise) in matrix(True):
 for method,params in chosen.items():
  count=[0]
  def counted(*args,**kwargs):count[0]+=1;return saved(*args,**kwargs)
  np.linalg.svd=counted
  try: rows=track(arm,path,method,*params,noise=noise)
  finally:np.linalg.svd=saved
  assert count[0]==len(rows)==len(path)-1;svd_counts[method]=svd_counts.get(method,0)+count[0];lo=min(r['sigma_min'] for r in rows);hi=max(r['sigma_min'] for r in rows);entry=region.setdefault(meta['group'],[np.inf,-np.inf]);entry[0]=min(entry[0],lo);entry[1]=max(entry[1],hi)
  previous=arm.q0
  for row in rows:
   q=np.array([row[f'q{k}'] for k in (1,2,3)]);v=np.array([row[f'vel{k}'] for k in (1,2,3)]);cmd=np.array([row[f'cmd{k}'] for k in (1,2,3)]);expected=np.clip(cmd,np.maximum(-arm.speed,(arm.lower-previous)/arm.dt),np.minimum(arm.speed,(arm.upper-previous)/arm.dt));np.testing.assert_allclose(v,expected,atol=1e-14);np.testing.assert_allclose(q,previous+arm.dt*v,atol=1e-14);assert np.all(q>=arm.lower) and np.all(q<=arm.upper) and np.all(abs(v)<=arm.speed);previous=q
print('all 48 holdout traces: common boxes and one SVD per step PASS',json.dumps({'sigma_min_ranges_m_per_rad':region,'svd_calls':svd_counts}))
# Independent calibration selection and aggregate reconstruction from saved CSV.
p=Path('docs/reviews/research-b-v1-evidence/study');train=list(csv.DictReader((p/'calibration.csv').open()));hold=list(csv.DictReader((p/'holdout.csv').open()));results=json.loads((p/'results.json').read_text());assert len(train)==72 and len(hold)==48;selection={}
for method in ('fixed-dls','adaptive-dls'):
 groups={}
 for r in train:
  if r['method']==method:groups.setdefault((float(r['amplitude']),float(r['threshold'])),[]).append(r)
 assert len(groups)==6 and all(len(v)==6 for v in groups.values());scores={k:(np.mean([float(v['rms_m']) for v in rows]),np.mean([float(v['peak_rad_s2']) for v in rows])) for k,rows in groups.items()};cap=min(v[0] for v in scores.values())*1.1+1e-5;winner=min((k for k,v in scores.items() if v[0]<=cap),key=lambda k:scores[k][1]);assert list(winner)==chosen[method];selection[method]={'winner':winner,'error_ceiling_m':cap,'candidates':[{'params':k,'mean_rms_m':v[0],'mean_peak_rad_s2':v[1]} for k,v in scores.items()]}
assert {float(r['dt']) for r in train}=={.02};assert {float(r['dt']) for r in hold}=={.01,.025};assert not any(r['group']=='unreachable' for r in train)
for group,methods in results['groups'].items():
 for method,values in methods.items():
  selected=[r for r in hold if r['group']==group and r['method']==method]
  for metric,value in values.items():assert float(np.mean([float(r[metric]) for r in selected]))==value
a,f=results['groups']['near']['adaptive-dls'],results['groups']['near']['fixed-dls'];conditions={'near_error_ok':a['rms_m']<=1.1*f['rms_m']+1e-5,'near_peak_ok':a['peak_rad_s2']<=.7*f['peak_rad_s2']+1e-6,'far_error_ok':results['groups']['far']['adaptive-dls']['rms_m']<=1.1*results['groups']['far']['pinv']['rms_m']+1e-5};assert results['H1']==(conditions['near_error_ok'] and conditions['near_peak_ok']);assert results['H2']==conditions['far_error_ok']
for name in ('selected.json','calibration.csv','holdout.csv','results.json'): assert (p/name).read_bytes()==(Path('evidence/study')/name).read_bytes()
print('independent calibration-only selection / held-out aggregation / negative H1 PASS',json.dumps({'selection':selection,'hypothesis_components':conditions}))
# Persisted demo: rederive request, executed motion and every reported residual/metric.
demo=Path('docs/reviews/research-b-v1-evidence/demo');arm=Arm(**json.loads(Path('examples/arm.json').read_text()));path=np.loadtxt('examples/path.csv',delimiter=',',skiprows=1);raw=list(csv.DictReader((demo/'trace.csv').open()));rows=[{k:float(v) for k,v in r.items()} for r in raw];previous=arm.q0.copy();last_v=np.zeros(3)
for i,row in enumerate(rows):
 start=direct(arm.lengths,previous);q=np.array([row[f'q{k}'] for k in (1,2,3)]);v=np.array([row[f'vel{k}'] for k in (1,2,3)]);end=direct(arm.lengths,q);J=jacobian(arm.lengths,previous);request=(path[i+1]-path[i])/arm.dt+5*(path[i]-start);np.testing.assert_allclose([row['x'],row['y']],end,atol=3e-15);np.testing.assert_allclose([row['linear_residual_mps'],row['actual_residual_mps'],row['integration_residual_m']],[np.linalg.norm(J@v-request),np.linalg.norm((end-start)/arm.dt-request),np.linalg.norm(end-start-arm.dt*(J@v))],atol=1e-13);np.testing.assert_allclose([row[f'acc{k}'] for k in (1,2,3)],(v-last_v)/arm.dt,atol=1e-13);previous=q;last_v=v
stored=json.loads((demo/'metrics.json').read_text());np.testing.assert_allclose(list(metrics(rows).values()),list(stored.values()),rtol=5e-15,atol=0);print('reopened demo command/execution/time/linear/nonlinear residuals and metrics PASS',json.dumps(metrics(rows)))
print('ALL INDEPENDENT PROBES PASSED; exact radial stagnation is a reproduced local-method boundary')
