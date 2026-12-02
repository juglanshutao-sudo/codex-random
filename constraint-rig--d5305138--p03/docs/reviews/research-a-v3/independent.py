"""Independent A: exact free parallelogram, driven scalar equation, clock audit."""
from pathlib import Path
import sys,json,csv,math,hashlib
import numpy as np
from scipy.integrate import solve_ivp
from PIL import Image
root=Path(__file__).resolve().parents[3];sys.path.insert(0,str(root));out=Path(__file__).parent
from constraint_rig.model import Rig
from constraint_rig.solver import simulate,WEIGHTS
coords=('bx','by','cx','cy');vels=('vbx','vby','vcx','vcy')
def vec(row,keys):return np.array([float(row[k]) for k in keys])
def exact(theta,omega,a=.6,d=1.4):
 b=a*np.array([math.cos(theta),math.sin(theta)]);v=a*omega*np.array([-math.sin(theta),math.cos(theta)])
 return np.r_[b,b+[d,0]],np.r_[v,v]
free=[];driven=[]
for n in (10,20,40,80):
 rig=Rig(lengths=(.6,1.4,.6),gravity=0,drive=0,speed=1.1,steps=n,tolerance=1e-14,duration=.4)
 q0,v0=exact(rig.angle,rig.speed)
 for method in ('rattle','triple'):
  rows,info=simulate(rig,method,(q0.copy(),v0.copy()),audit=True)
  weights=WEIGHTS if method=='triple' else (1.,)
  angle=rig.angle+n*sum(math.asin(w*rig.duration/n*rig.speed) for w in weights)
  q,v=exact(angle,rig.speed);true_q,true_v=exact(rig.angle+rig.speed*rig.duration,rig.speed)
  free.append({'n':n,'method':method,'status':info['status'],'analytic_discrete_state_error':float(np.linalg.norm(np.r_[vec(rows[-1],coords)-q,vec(rows[-1],vels)-v])),'continuous_position_error':float(np.linalg.norm(vec(rows[-1],coords)-true_q)),'force_calls':info['force']})
# An analytic geometry independent of circle intersections: C=D+B, constant reduced mass.
def rhs(t,y):
 theta,omega,work=y;force=2*math.sin(3*t)
 return [omega,-9.81/.6*math.cos(theta)-force*math.sin(theta)/(2.6*.6),force*(-.6*math.sin(theta)*omega)]
ref=solve_ivp(rhs,(0,.25),[.8,.4,0],method='DOP853',rtol=2e-13,atol=2e-15)
fine=solve_ivp(rhs,(0,.25),[.8,.4,0],method='DOP853',rtol=3e-14,atol=3e-16)
qt,vt=exact(fine.y[0,-1],fine.y[1,-1]);gap=float(np.linalg.norm(exact(ref.y[0,-1],ref.y[1,-1])[0]-qt))
for method in ('rattle','triple','rk4'):
 prev=None
 for n in (10,20,40,80):
  rig=Rig(lengths=(.6,1.4,.6),masses=(1,1.6),gravity=9.81,drive=2,steps=n,tolerance=1e-14,duration=.25)
  rows,info=simulate(rig,method,exact(.8,.4),audit=True);q=vec(rows[-1],coords);v=vec(rows[-1],vels)
  err=float(np.linalg.norm(q-qt));back,rev=simulate(rig,method,(q,v),backward=True,audit=True)
  returnerr=float(np.linalg.norm(np.r_[vec(back[-1],coords)-exact(.8,.4)[0],vec(back[-1],vels)-exact(.8,.4)[1]]))
  power=np.array([2*math.sin(3*r['time'])*r['vcx'] for r in rows]);trap=float(np.sum((power[1:]+power[:-1])*.25/n/2))
  driven.append({'n':n,'method':method,'status':info['status'],'position_error':err,'adjacent_order':math.log2(prev/err) if prev else None,'oracle_refinement_gap':gap,'return_state_error':returnerr,'logged_work_error_vs_recomputed_trapezoid':rows[-1]['work_J']-trap,'work_error_vs_scalar_reference':rows[-1]['work_J']-float(fine.y[2,-1]),'force_calls':info['force']});prev=err
# Instrument actual force and Jacobian calls without editing production.
clockrig=Rig(drive=2,steps=20,tolerance=1e-12);times=[];jacs=[]
orig_f,orig_j=clockrig.force,clockrig.jac
clockrig.force=lambda t:(times.append(t),orig_f(t))[1]
clockrig.jac=lambda q:(jacs.append(1),orig_j(q))[1]
rows,info=simulate(clockrig,'triple',audit=True);expected=[]
for k in range(clockrig.steps):
 clock=k*clockrig.duration/clockrig.steps
 for w in WEIGHTS:
  h=w*clockrig.duration/clockrig.steps;expected.extend((clock,clock+h));clock+=h
clock_result={'force_calls_observed':len(times),'force_calls_reported':info['force'],'min_time':min(times),'max_time':max(times),'max_clock_error':float(np.max(np.abs(np.array(times)-expected))),'jacobian_calls_observed':len(jacs),'jacobian_calls_reported_total':info['jacobian']+info['diagnostic_jacobians'],'initialization_solves':info['initialization_solves']}
(out/'force-clock.json').write_text(json.dumps({'observed_times':times,'expected_times':expected,'summary':clock_result},indent=2)+'\n')
# Independent raw regrouping of order and pair claims; all failures retained.
regular=list(csv.DictReader((root/'evidence/composition/regular.csv').open()));tight=[r for r in regular if float(r['tolerance'])==1e-12]
pairs=[];orders=[]
for sign,drive in [(-1,0),(1,0),(1,2)]:
 for budget in (120,240,480,960):
  group={r['method']:r for r in tight if int(r['sign'])==sign and float(r['drive'])==drive and int(r['requested_force'])==budget}
  pairs.append({'sign':sign,'drive':drive,'budget':budget,'triple_beats_rattle':float(group['triple']['endpoint_m'])<float(group['rattle']['endpoint_m']),'triple_beats_rk4':float(group['triple']['endpoint_m'])<float(group['rk4']['endpoint_m'])})
 for tol in (1e-12,1e-8):
  selected=sorted([r for r in regular if int(r['sign'])==sign and float(r['drive'])==drive and float(r['tolerance'])==tol and r['method']=='triple'],key=lambda x:int(x['requested_force']))
  orders.append({'sign':sign,'drive':drive,'tol':tol,'finest_order':math.log2(float(selected[-2]['endpoint_m'])/float(selected[-1]['endpoint_m']))})
replay={p.name:p.read_bytes()==(root/'evidence/composition'/p.name).read_bytes() for p in (out/'replay').iterdir() if p.suffix in ('.csv','.json') and p.name!='timings.csv'}
manifest=json.loads((out/'source-manifest.json').read_text());mismatch=[f['path'] for f in manifest['files'] if hashlib.sha256((root/f['path']).read_bytes()).hexdigest()!=f['sha256']]
im=Image.open(root/'evidence/composed-motion.gif');durations=[]
for i in range(im.n_frames):im.seek(i);durations.append(im.info.get('duration',0))
im.seek(im.n_frames//2);im.convert('RGB').save(out/'composed-midpoint.png')
video={'frames':im.n_frames,'playback_duration_s':sum(durations)/1000,'frame_duration_ms_range':[min(durations),max(durations)]}
result={'reviewer':'/root/research_a','source_mismatches':mismatch,'weights':list(WEIGHTS),'weight_sum':sum(WEIGHTS),'cubic_sum':sum(w**3 for w in WEIGHTS),'free_parallelogram':free,'driven_independent_scalar':driven,'clock_audit':clock_result,'raw_pair_comparisons':pairs,'raw_orders':orders,'fresh_replay_nontiming_byte_equal':replay,'gif_inspection':video}
(out/'independent-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
assert not mismatch
assert max(v['analytic_discrete_state_error'] for v in free)<1e-10
assert max(v['max_clock_error'] for v in [clock_result])<1e-14
assert clock_result['force_calls_observed']==clock_result['force_calls_reported']
assert clock_result['jacobian_calls_observed']==clock_result['jacobian_calls_reported_total']
assert all(replay.values())
assert all(x['triple_beats_rattle'] and not x['triple_beats_rk4'] for x in pairs)
