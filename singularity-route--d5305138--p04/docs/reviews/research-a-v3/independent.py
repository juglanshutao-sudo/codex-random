"""Independent A audit: complex FK, candidate geometry, exact witness, raw metrics.
Run OPENBLAS_NUM_THREADS=1 python docs/reviews/research-a-v3/independent.py
"""
from pathlib import Path
import sys,json,csv,math,hashlib
from collections import defaultdict
import numpy as np
root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root));out=Path(__file__).parent
import singularity_route.control as control
import singularity_route.escape as escape
from singularity_route.control import Arm,track,METHODS
from singularity_route.escape import Policy

def fk(l,q):
 z=np.sum(np.asarray(l)*np.exp(1j*np.cumsum(q)));return np.array([z.real,z.imag])
def jac(l,q):
 z=np.asarray(l)*np.exp(1j*np.cumsum(q));s=1j*np.cumsum(z[::-1])[::-1];return np.array([s.real,s.imag])
def read(p):return list(csv.DictReader(p.open()))
def vec(r,p):return np.array([float(r[f'{p}{i}']) for i in (1,2,3)])
def write(p,rows):
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
summary=read(root/'evidence/escape/summary.csv');audits=[]
for s in summary:
 folder=root/'evidence/escape'/s['case'];a=Arm(**json.loads((folder/'arm.json').read_text()));path=np.array([[float(r['x']),float(r['y'])] for r in read(folder/'path.csv')]);rows=read(folder/f"{s['method']}-{s['mode']}.csv")
 q=a.q0.copy();prev=np.zeros(3);max_fk=max_step=max_acc=max_geom=max_candidate=max_cmd=0.;metric=[];min_margin=1.;counts=defaultdict(int)
 for k,r in enumerate(rows):
  target=path[k+1];start=fk(a.lengths,q);J=jac(a.lengths,q);v=vec(r,'vel');current=vec(r,'q');base=vec(r,'base_vel');cmd=vec(r,'cmd')
  max_step=max(max_step,float(np.max(np.abs(q+a.dt*v-current))));max_acc=max(max_acc,float(np.max(np.abs((v-prev)/a.dt-vec(r,'acc')))))
  end=fk(a.lengths,current);max_fk=max(max_fk,float(np.linalg.norm(end-[float(r['x']),float(r['y'])])))
  request=(path[k+1]-path[k])/a.dt+5*(path[k]-start)
  max_geom=max(max_geom,abs(np.linalg.norm(end-target)-float(r['error_m'])),abs(np.linalg.norm(J@v-request)-float(r['linear_residual_mps'])),abs(np.linalg.norm(end-start-a.dt*J@v)-float(r['integration_residual_m'])))
  assert np.max(abs(v)-a.speed)<1e-12 and np.min(current-a.lower)>-1e-12 and np.min(a.upper-current)>-1e-12
  assert np.max(abs(base-np.clip(cmd,np.maximum(-a.speed,(a.lower-q)/a.dt),np.minimum(a.speed,(a.upper-q)/a.dt))))<1e-12
  if s['case']=='ordinary':
   lam=float(r['damping'])
   aug=np.vstack((J,lam*np.eye(3))) if lam else J
   rhs=np.r_[request,np.zeros(3)] if lam else request
   independent_cmd=np.linalg.lstsq(aug,rhs,rcond=1e-10)[0]
   max_cmd=max(max_cmd,float(np.max(abs(cmd-independent_cmd))))
  stationary=np.linalg.norm(start-target)>1e-6*sum(a.lengths) and np.max(abs(a.dt*base))<=1e-10
  assert int(r['stationary'])==int(stationary)
  trials=json.loads(r['candidates_json']);P=np.eye(3)-np.linalg.pinv(J,rcond=1e-10)@J
  for tr in trials:
   if tr['status']!='evaluated':continue
   d=P[:,abs(tr['direction'])-1]*np.sign(tr['direction']);h=np.clip(.05*d/np.max(abs(d)),np.maximum(-a.speed*a.dt,a.lower-q),np.minimum(a.speed*a.dt,a.upper-q))
   actual=float(np.linalg.norm(fk(a.lengths,np.clip(q+h,a.lower,a.upper))-target))
   max_candidate=max(max_candidate,float(np.max(abs(h-np.array(tr['step'])))),abs(actual-tr['distance']))
  if trials:
   baseline=float(np.linalg.norm(fk(a.lengths,np.clip(q+a.dt*base,a.lower,a.upper))-target))
   max_candidate=max(max_candidate,abs(baseline-float(r['baseline_distance'])))
   if int(r['accepted']):
    chosen=float(r['chosen_distance']);margin=min(float(r['current_distance']),baseline)-chosen
    min_margin=min(min_margin,margin);assert margin>1e-12*sum(a.lengths)-1e-15
    assert chosen<=min(t['distance'] for t in trials if t['status']=='evaluated')+1e-14
  assert int(r['attempts'])==len(trials)
  assert int(r['skips'])==sum(t['status']!='evaluated' for t in trials)
  assert int(r['probe_fk'])==sum(t['status']=='evaluated' for t in trials)
  assert int(r['rejected'])==int(r['probe_fk'])-int(r['accepted'])
  for name in ('attempts','skips','probe_fk','comparison_fk','extra_svd','accepted','stationary'):counts[name]+=int(r[name])
  metric.append(np.linalg.norm(end-target));q=current;prev=v
 max_metric=max(abs(float(s['rms_m'])-float(np.sqrt(np.mean(np.square(metric))))),abs(float(s['final_m'])-metric[-1]),abs(float(s['peak_velocity'])-max(abs(vec(r,'vel')).max() for r in rows)),abs(float(s['peak_rad_s2'])-max(abs(vec(r,'acc')).max() for r in rows)))
 assert all(counts[name]==int(s[name]) for name in counts)
 assert max(max_fk,max_step,max_acc,max_geom,max_candidate,max_metric,max_cmd)<1e-10
 audits.append({'case':s['case'],'method':s['method'],'mode':s['mode'],'steps':len(rows),'max_complex_fk_error':max_fk,'max_integration_error':max_step,'max_acc_error':max_acc,'max_residual_error':max_geom,'max_candidate_error':max_candidate,'max_augmented_ls_command_error_ordinary':max_cmd,'summary_max_error':max_metric,'peak_distance_m':max(metric),'minimum_acceptance_improvement_m':min_margin if counts['accepted'] else None,'counts':dict(counts)})
# Instrument actual work for known and outward, all methods; source functions unmodified.
winners=json.loads((root/'evidence/study/selected.json').read_text());work=[]
arm=Arm([.5,.3,.2],[0]*3,[-np.pi]*3,[np.pi]*3,[2]*3,.05);path=np.array([[1,0]]+[[.95,0]]*20)
for label,radius in [('known',.95),('outward',1.05)]:
 for method in METHODS:
  seen=dict(base_fk=0,poll_fk=0,svd=0);bf,pf,sv=control.fk,escape.fk,np.linalg.svd
  def base_fk(*args):seen['base_fk']+=1;return bf(*args)
  def poll_fk(*args):seen['poll_fk']+=1;return pf(*args)
  def svd(*args,**kw):seen['svd']+=1;return sv(*args,**kw)
  control.fk,escape.fk,np.linalg.svd=base_fk,poll_fk,svd
  try:r=track(arm,np.array([[1,0]]+[[radius,0]]*20),method,*winners[method],policy=Policy())
  finally:control.fk,escape.fk,np.linalg.svd=bf,pf,sv
  assert seen==dict(base_fk=40,poll_fk=sum(x['comparison_fk']+x['probe_fk'] for x in r),svd=20)
  work.append({'case':label,'method':method,**seen})
# Exact geometry witnesses and an explicit reachable failure of fixed step polling.
small=[]
for radius in (.95,.99999):
 theta=math.acos(radius);witness=np.array([-theta,2*theta,0]);werr=float(np.linalg.norm(fk(arm.lengths,witness)-[radius,0]))
 for method in METHODS:
  r=track(arm,np.array([[1,0]]+[[radius,0]]*20),method,*winners[method],policy=Policy());write(out/f'counterexample-{radius}-{method}.csv',r)
  small.append({'radius':radius,'method':method,'witness':witness.tolist(),'witness_error':werr,'final_error':r[-1]['error_m'],'attempts':sum(x['attempts'] for x in r),'accepts':sum(x['accepted'] for x in r)})
# Frame/unit covariance with identical physical target; fixed-offset noisy objective.
equiv=[];phi=.7;R=np.array([[math.cos(phi),-math.sin(phi)],[math.sin(phi),math.cos(phi)]]);shift=np.array([phi,0,0])
for method in METHODS:
 r=track(arm,path,method,*winners[method],policy=Policy())
 rot=Arm(arm.lengths,arm.q0+shift,arm.lower+shift,arm.upper+shift,arm.speed,arm.dt)
 s=track(rot,path@R.T,method,*winners[method],policy=Policy())
 mm=Arm(1000*arm.lengths,arm.q0,arm.lower,arm.upper,arm.speed,arm.dt)
 u=track(mm,1000*path,method,*(1000*np.array(winners[method])),policy=Policy())
 qdiff=max(np.max(abs(vec(x,'q')-shift-vec(y,'q'))) for x,y in zip(s,r));udiff=max(np.max(abs(vec(x,'q')-vec(y,'q'))) for x,y in zip(u,r))
 errdiff=max(abs(x['error_m']/1000-y['error_m']) for x,y in zip(u,r))
 noisy=track(arm,path,method,*winners[method],noise=np.tile([.002,0],(21,1)),policy=Policy());first=noisy[0]
 assert abs(first['current_distance']-.052)<1e-14
 for tr in json.loads(first['candidates_json']):
  if tr['status']=='evaluated':assert abs(tr['distance']-np.linalg.norm(fk(arm.lengths,np.array(tr['step']))-np.array([.948,0])))<1e-14
 equiv.append({'method':method,'rotation_q_error':float(qdiff),'unit_q_error':float(udiff),'unit_distance_error':float(errdiff),'fixed_noise_current_distance':first['current_distance']})
 assert max(qdiff,udiff,errdiff)<1e-10
# A full-rank Jacobian with one null-projector axis zero: skips consume the budget.
q=np.array([0,.5,0]);a=Arm([.5,.3,.2],q,q-1,q,[2]*3,.05);p=fk(a.lengths,q);j=jac(a.lengths,q)
r=track(a,np.array([p,p+.05*j[:,0]]),'pinv',policy=Policy(budget=6));skip={k:r[0][k] for k in ('decision','attempts','skips','probe_fk','comparison_fk','budget_left')};assert skip['attempts']==6 and skip['skips']==2 and skip['probe_fk']==4
# Actual canonical source changes are four restored visuals only.
m=json.loads((out/'source-manifest.json').read_text());old=json.loads((out/'source-manifest-a5fb.json').read_text());oldfiles={r['path']:r for r in old['files']}
mismatch=[f['path'] for f in m['files'] if hashlib.sha256((root/f['path']).read_bytes()).hexdigest()!=f['sha256']]
changes=[f for f in m['files'] if f['path'] not in oldfiles or f!=oldfiles[f['path']]]
replay={str(p.relative_to(out/'replay')):p.read_bytes()==(root/'evidence/escape'/p.relative_to(out/'replay')).read_bytes() for p in (out/'replay').rglob('*') if p.suffix in ('.csv','.json','.svg')}
# Independently recompute V1 calibration selection and held-out comparisons.
train=read(root/'evidence/study/calibration.csv');selected={};means={}
for method in ('fixed-dls','adaptive-dls'):
 groups={}
 for r in train:
  if r['method']==method:groups.setdefault((float(r['amplitude']),float(r['threshold'])),[]).append(r)
 scores={k:(np.mean([float(x['rms_m']) for x in rs]),np.mean([float(x['peak_rad_s2']) for x in rs])) for k,rs in groups.items()};cap=min(v[0] for v in scores.values())*1.1+1e-5
 selected[method]=list(min((k for k,v in scores.items() if v[0]<=cap),key=lambda k:scores[k][1]));assert selected[method]==winners[method]
hold=read(root/'evidence/study/holdout.csv')
for group in ('near','far','unreachable'):
 means[group]={method:{k:float(np.mean([float(r[k]) for r in hold if r['group']==group and r['method']==method])) for k in ('rms_m','peak_rad_s2','travel_ratio')} for method in METHODS}
a,f=means['near']['adaptive-dls'],means['near']['fixed-dls'];H1=a['rms_m']<=1.1*f['rms_m']+1e-5 and a['peak_rad_s2']<=.7*f['peak_rad_s2']+1e-6;H2=means['far']['adaptive-dls']['rms_m']<=1.1*means['far']['pinv']['rms_m']+1e-5
result={'reviewer':'/root/research_a','source_mismatches':mismatch,'source_changes_from_a5fb':changes,'raw_audits':audits,'actual_work':work,'analytic_witness_and_counterexample':small,'equivariance_and_noise':equiv,'zero_direction_budget_probe':skip,'fresh_full_replay_byte_equal':replay,'recomputed_calibration_winners':selected,'recomputed_holdout_means':means,'recomputed_H1':bool(H1),'recomputed_H2':bool(H2)}
(out/'independent-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
assert not mismatch and len(changes)==4
assert all(replay.values())
assert not H1 and H2
