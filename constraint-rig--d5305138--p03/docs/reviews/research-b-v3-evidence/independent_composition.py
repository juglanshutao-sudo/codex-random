"""B: nonlinear exact pendulum, exact finite-step circle map and work audit.
The gravity reference uses a Jacobi elliptic solution; no integration/chart
routine constructs its reference states. Derived finite-step phase also checks
negative substeps and identifies a genuinely infeasible second inner step.
"""
from pathlib import Path
from dataclasses import asdict
import json,math
import numpy as np
import mpmath as mp
from constraint_rig.model import Rig
from constraint_rig.solver import simulate,WEIGHTS
from constraint_rig.chart import reference
E=Path(__file__).parent
KEYS=('bx','by','cx','cy','vbx','vby','vcx','vcy')
def vector(row):return np.array([row[k] for k in KEYS])
def endpoint(theta,omega,l,d):
    r=np.array([math.cos(theta),math.sin(theta)])*l
    v=np.array([-r[1],r[0]])*omega
    return np.r_[r,r+[d,0],v,v]

# Fixed, independent physical nonlinear solution: parallelogram is a pendulum.
base=dict(pivot=(1.4,0.),lengths=(.7,1.4,.7),masses=(.8,2.1),angle=-math.pi/2+.6,
          speed=0.,sign=-1,gravity=9.81,drive=0.,duration=.4,tolerance=1e-13)
def elliptic_state(t,dps=90):
    with mp.workdps(dps):
        l=mp.mpf(base['lengths'][0]); d=mp.mpf(base['pivot'][0]); g=mp.mpf(base['gravity'])
        amplitude=mp.mpf(base['angle'])+mp.pi/2; k=mp.sin(amplitude/2); m=k*k; freq=mp.sqrt(g/l)
        u=mp.ellipk(m)-freq*mp.mpf(float(t)); sn=mp.ellipfun('sn',u,m); cn=mp.ellipfun('cn',u,m)
        theta=2*mp.asin(k*sn)-mp.pi/2; omega=-2*k*freq*cn
        x=l*mp.cos(theta); y=l*mp.sin(theta); vx=-omega*y; vy=omega*x
        return np.array([float(v) for v in (x,y,x+d,y,vx,vy,vx,vy)])
ref90=elliptic_state(.4);ref130=elliptic_state(.4,130)
assert np.array_equal(ref90,ref130)
rig=Rig(**base)
np.testing.assert_allclose(np.r_[*rig.initial()],elliptic_state(0),atol=8e-16,rtol=0)
chart=reference(rig.anchor,rig.pivot,rig.lengths,rig.masses,rig.angle,rig.speed,rig.sign,rig.force,[0,.2,.4],rtol=2e-13,atol=2e-15)
chart_error=max(float(np.linalg.norm(a-elliptic_state(t))) for a,t in zip(chart,[0,.2,.4]))
assert chart_error<2e-11
results=[]
for method,cost in (('rattle',2),('rk4',4),('triple',6)):
    errors=[]
    for budget in (120,240,480,960):
        r=Rig(**base,steps=budget//cost); rows,info=simulate(r,method,audit=True)
        assert info['status']=='ok' and info['force']==budget
        actual=vector(rows[-1]); err=float(np.linalg.norm(actual[:4]-ref90[:4])); errors.append(err)
        max_phase=max(float(np.linalg.norm(vector(row)-elliptic_state(row['time']))) for row in rows)
        rec=dict(method=method,budget=budget,endpoint_m=err,maximum_phase_m=max_phase,
                 max_energy_drift_J=max(abs(row['energy_J']-rows[0]['energy_J']) for row in rows),
                 actual_force=info['force'],substeps=info['substeps_completed'])
        results.append(rec);print(json.dumps(rec),flush=True)
    order=math.log2(errors[-2]/errors[-1])
    assert (1.8<order<2.2) if method=='rattle' else (3.7<order<4.3), (method,order)
    results[-1]['finest_order']=order

# Exact finite-step RATTLE map on a force-free regular parallelogram.
# Tangential displacement l*w*h implies delta=asin(w*h), and velocity
# projection preserves angular speed. Composition phase sums signed deltas.
phase_records=[]
for n in (2,4,8):
    r=Rig(pivot=(1.4,0.),lengths=(.7,1.4,.7),masses=(.8,2.1),angle=.8,
          speed=.7,gravity=0.,duration=.4,steps=n,tolerance=1e-13)
    rows,info=simulate(r,'triple',audit=True);assert info['status']=='ok'
    h=r.duration/r.steps
    phase_step=sum(math.asin(w*r.speed*h) for w in WEIGHTS)
    deviations=[]
    for j,row in enumerate(rows):
        exact=endpoint(r.angle+j*phase_step,r.speed,.7,1.4)
        deviations.append(float(np.linalg.norm(vector(row)-exact)))
    assert max(deviations)<3e-12
    phase_records.append(dict(steps=n,exact_macro_phase_rad=phase_step,max_map_error=max(deviations),
                              phase_error_from_true_motion=n*phase_step-r.speed*r.duration))

# Instrument actual force, Jacobian and solve work, including a stage-2 failure.
def instrument(rig,method):
    actual={'force_times':[],'force_values':[],'jac':0,'solve':0}
    f,j,solve=rig.force,rig.jac,np.linalg.solve
    def force(t):
        value=f(t);actual['force_times'].append(t);actual['force_values'].append(value.tolist());return value
    def jac(q):actual['jac']+=1;return j(q)
    def linear(a,b):actual['solve']+=1;return solve(a,b)
    rig.force,rig.jac=force,jac;np.linalg.solve=linear
    try:rows,info=simulate(rig,method,audit=True)
    finally:np.linalg.solve=solve;rig.force,rig.jac=f,j
    assert len(actual['force_times'])==info['force']
    assert actual['jac']==info['jacobian']+info['diagnostic_jacobians']
    assert actual['solve']==info['solve']+info['initialization_solves']
    assert info['cost']==sum(info[k] for k in ('force','constraint','jacobian','solve'))
    return rows,info,actual
work_records=[]
for method in ('rattle','rk4','triple'):
    r=Rig(duration=.03,steps=1,drive=2.)
    rows,info,actual=instrument(r,method);assert info['status']=='ok'
    if method=='triple':
        a=1/(2-2**(1/3)); expected=.03*np.array([0,a,a,1-a,1-a,1])
        np.testing.assert_allclose(actual['force_times'],expected,atol=2e-17,rtol=0)
        assert min(actual['force_times'])<0 and max(actual['force_times'])>r.duration
        for t,value in zip(actual['force_times'],actual['force_values']):assert value[2]==2*math.sin(3*t)
        end=vector(rows[-1]); back,rev=simulate(r,method,(end[:4],end[4:]),backward=True,audit=True)
        assert rev['status']=='ok' and rev['initialization_solves']==0
        assert np.linalg.norm(vector(back[-1])-vector(rows[0]))<1e-10
    work_records.append(dict(kind='regular',method=method,info=info,actual=actual))
r=Rig(pivot=(1.4,0.),lengths=(.7,1.4,.7),masses=(.8,2.1),angle=.8,speed=1.,gravity=0.,
      duration=.65,steps=1,tolerance=1e-13)
(E/'stage2-failure-input.json').write_text(json.dumps({k:v for k,v in asdict(r).items()},indent=2)+'\n')
rows,info,actual=instrument(r,'triple')
a=WEIGHTS[0];b=WEIGHTS[1]
assert abs(a*r.duration)<1 and abs(b*r.duration)>1
assert info['status']=='failed' and info['reason']=='newton_limit'
assert info['failed_substage']==2 and info['substeps_attempted']==2 and info['substeps_completed']==1
assert info['force']==3 and info['accepted_steps']==0 and len(rows)==1
assert info['failure_time']<0 and info['failure_macro_endpoint']==.65
np.testing.assert_allclose(actual['force_times'],[0,a*.65,a*.65],atol=2e-16,rtol=0)
work_records.append(dict(kind='second_stage_infeasible',method='triple',info=info,actual=actual))
result=dict(gravity_oracle='Jacobi elliptic pendulum, 90/130 digits',oracle_endpoint=ref90.tolist(),
            chart_reference_max_phase_error=chart_error,gravity_results=results,finite_map_checks=phase_records,
            instrumented_runs=work_records,all_passed=True)
(E/'independent-composition-results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'all_passed':True,'chart_reference_max_phase_error':chart_error,'finite_map_checks':phase_records,
                  'stage2_failure':info},indent=2))
