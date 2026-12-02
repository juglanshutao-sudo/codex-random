"""Independent B-role mechanics, quadrature, accounting and raw-data audit."""
import csv,json,platform,sys
from dataclasses import asdict
from pathlib import Path
import numpy as np, scipy, mpmath as mp
from constraint_rig.model import Rig
from constraint_rig.solver import Work,simulate
from constraint_rig.chart import chart,reference
print(json.dumps({'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__,'mpmath':mp.__version__,'platform':platform.platform()}))
# Independent trigonometric circle construction and high-precision differentiation.
mp.mp.dps=40; ma=mp.mpf('.6'); mb=mp.mpf('1.15'); mc=mp.mpf('1'); pivot=mp.mpf('1.4')
def geom(theta,sign=1):
 bx,by=ma*mp.cos(theta),ma*mp.sin(theta); dx,dy=pivot-bx,-by; d=mp.sqrt(dx*dx+dy*dy); alpha=mp.atan2(dy,dx); beta=mp.acos((d*d+mb*mb-mc*mc)/(2*d*mb)); direction=alpha+sign*beta
 return [bx,by,bx+mb*mp.cos(direction),by+mb*mp.sin(direction)]
for sign in (-1,1):
 for theta in (.65,.8,1.0):
  q,t,k=chart((0,0),(1.4,0),(.6,1.15,1),theta,sign); x=mp.mpf(theta); target=np.array([float(v) for v in geom(x,sign)]); td=np.array([float(mp.diff(lambda z:geom(z,sign)[i],x)) for i in range(4)]); kd=np.array([float(mp.diff(lambda z:geom(z,sign)[i],x,2)) for i in range(4)])
  np.testing.assert_allclose(q,target,atol=2e-14);np.testing.assert_allclose(t,td,atol=2e-14);np.testing.assert_allclose(k,kd,atol=4e-14)
print('independent trigonometric geometry / first and second derivatives PASS')
# Force-free motion: E=.5 I(theta)*omega^2 is constant. Integrate dt/dtheta analytically by quadrature, without an ODE solver.
masses=[mp.mpf(1),mp.mpf(1),mp.mpf('1.6'),mp.mpf('1.6')]; theta0=mp.mpf('.8'); omega0=mp.mpf('.4'); duration=mp.mpf('.4')
def inertia(theta): return sum(masses[i]*mp.diff(lambda z:geom(z)[i],theta)**2 for i in range(4))
I0=inertia(theta0); target_action=duration*omega0*mp.sqrt(I0); theta1=mp.findroot(lambda x:mp.quad(lambda z:mp.sqrt(inertia(z)),[theta0,x])-target_action,(mp.mpf('.94'),mp.mpf('.98'))); omega1=omega0*mp.sqrt(I0/inertia(theta1)); exact=np.array([float(v) for v in geom(theta1)]+[float(mp.diff(lambda z:geom(z)[i],theta1)*omega1) for i in range(4)])
r=Rig(gravity=0,drive=0,steps=40); ref=reference(r.anchor,r.pivot,r.lengths,r.masses,r.angle,r.speed,r.sign,r.force,[0,r.duration])[-1]; np.testing.assert_allclose(ref,exact,rtol=3e-11,atol=3e-12)
errors={}
for method in ('rattle','rk4'):
 rows,info=simulate(r,method); assert info['status']=='ok'; end=np.array([rows[-1][k] for k in ('bx','by','cx','cy','vbx','vby','vcx','vcy')]); error=float(np.linalg.norm(end-exact)); errors[method]=error; assert error<(2e-5 if method=='rattle' else 1e-8)
print('force-free conserved-energy quadrature reference PASS',json.dumps({'theta':float(theta1),'omega':float(omega1),'oracle_error':float(np.linalg.norm(ref-exact)),'phase_errors':errors}))
# Mass-metric projection: kinetic orthogonality and exact tangent constraint.
r=Rig();q,v=r.initial(); work=Work(r);trial=np.array([1.2,-.7,.3,.9]);projected=work.project_velocity(q,trial); correction=trial-projected; J=r.jac(q)
assert np.linalg.norm(J@projected)<1e-14; assert abs((r.mass*projected)@correction)<1e-13;np.testing.assert_allclose(work.project_velocity(q,projected),projected,atol=1e-14)
acc=work.rhs(.13,np.r_[q,v])[4:]; relative=np.array([v[:2],v[2:]-v[:2],v[2:]]);np.testing.assert_allclose(J@acc,-np.sum(relative*relative,axis=1),atol=1e-13); assert abs((r.mass*v)@acc+r.gravity*(r.masses@v[1::2]))<1e-12
print('mass-metric projection / acceleration constraint / conservative instantaneous power PASS')
# Independently instrument actual force, Jacobian and solve invocations including failed attempts.
class CountRig(Rig):
 def force(self,t): self.actual_force+=1;return super().force(t)
 def jac(self,q): self.actual_jac+=1;return super().jac(q)
account=[]
for method in ('rattle','rk4'):
 for failed in (False,True):
  r=CountRig(steps=1 if failed else 20,max_iterations=1 if failed else 15);r.actual_force=r.actual_jac=0;counter=[0];saved=np.linalg.solve
  def counted(*a,**k): counter[0]+=1;return saved(*a,**k)
  np.linalg.solve=counted
  try: rows,info=simulate(r,method)
  finally: np.linalg.solve=saved
  assert info['force']==r.actual_force;assert info['jacobian']+info['diagnostic_jacobians']==r.actual_jac;assert info['solve']+2==counter[0];assert info['cost']==sum(info[k] for k in ('force','constraint','jacobian','solve'))
  if failed: assert info['status']=='failed' and info['accepted_steps']==0 and info['failure_time']==r.duration and info['force']>0
  else: assert info['force']==r.steps*(2 if method=='rattle' else 4)
  account.append({'method':method,'forced_failure':failed,'reported':info,'actual_force':r.actual_force,'actual_jac':r.actual_jac,'actual_linear_solves_including_initial_chart':counter[0]})
print('independent instrumentation including failed work PASS',json.dumps(account))
# Recompute SI residuals, energy and trapezoidal work from stored actual example trajectory.
p=Path('docs/reviews/research-b-v1-evidence'); demo=p/'demo'; cfg=json.loads((demo/'rig.json').read_text()); rows=list(csv.DictReader((demo/'trajectory.csv').open())); r=Rig(**cfg);mass=np.repeat(r.masses,2); times=np.array([float(s['time']) for s in rows]); coords=np.array([[float(s[k]) for k in ('bx','by','cx','cy')] for s in rows]); vel=np.array([[float(s[k]) for k in ('vbx','vby','vcx','vcy')] for s in rows]); energy=.5*np.sum(mass*vel**2,axis=1)+r.gravity*(coords[:,1::2]@r.masses); power=r.drive*np.sin(r.frequency*times)*vel[:,2]; W=np.r_[0,np.cumsum(np.diff(times)*(power[1:]+power[:-1])/2)]
for i,row in enumerate(rows):
 rods=np.array([coords[i,:2]-r.anchor,coords[i,2:]-coords[i,:2],coords[i,2:]-r.pivot]);speed=np.array([vel[i,:2],vel[i,2:]-vel[i,:2],vel[i,2:]]);length=np.linalg.norm(rods,axis=1);radial=np.max(abs(np.sum(rods*speed,axis=1))/length)
 np.testing.assert_allclose([float(row['length_m']),float(row['radial_m_s']),float(row['energy_J']),float(row['work_J']),float(row['balance_J'])],[max(abs(length-r.lengths)),radial,energy[i],W[i],energy[i]-energy[0]-W[i]],atol=5e-13,rtol=1e-9)
print('reopened CSV SI residuals / energy / drive work PASS',json.dumps({'rows':len(rows),'duration':times[-1],'final_work_J':float(W[-1]),'maximum_balance_J':float(max(abs(energy-energy[0]-W)))}))
base=p/'study';tables={name:list(csv.DictReader((base/(name+'.csv')).open())) for name in ('fixed','matched','stress','h1','frontier')};res=json.loads((base/'results.json').read_text());assert res==json.loads(Path('evidence/study/results.json').read_text())
for name in tables: assert tables[name]==list(csv.DictReader((Path('evidence/study')/(name+'.csv')).open()))
assert len(tables['fixed'])==36 and len(tables['matched'])==12 and len(tables['stress'])==6
for s in tables['fixed']+tables['stress']: assert int(s['cost'])==sum(int(s[k]) for k in ('force','constraint','jacobian','solve'))
matched={}
for s in tables['matched']: matched.setdefault((s['sign'],s['paired_rk_steps']),{})[s['method']]=s
assert all(int(v['rattle']['total_force'])==int(v['rk4']['total_force']) for v in matched.values())
for method in ('rattle','rk4'): assert float(np.median([float(s['return_norm_m']) for s in tables['matched'] if s['method']==method]))==res['h2_medians_m'][method]
assert sum(s['passed']=='True' for s in tables['h1'])==res['h1_pass_count']==4; assert all(s['status']=='failed' for s in tables['stress'])
print('independent matched force budgets / H1 rejection / H2 medians / all failed stress retention PASS',json.dumps(res))
print('ALL INDEPENDENT PROBES PASSED')
