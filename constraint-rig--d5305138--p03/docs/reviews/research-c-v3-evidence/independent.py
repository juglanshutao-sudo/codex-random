"""Independent C geometry, physical trajectory, raw diagnostics and cost audit.

The algorithm under test is imported. Neither production chart/reference,
statistics, study, nor any A/B reviewer implementation is used as an oracle.
"""
from pathlib import Path
from collections import Counter
import sys,json,csv,math,hashlib
import numpy as np
from scipy.integrate import solve_ivp

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
sys.path.insert(0,str(PROJECT))
from constraint_rig.model import Rig
from constraint_rig.solver import simulate
FIELDS=('time','bx','by','cx','cy','vbx','vby','vcx','vcy')
def save(name,obj): (HERE/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def raw(rows): return np.asarray([[float(row[k]) for k in FIELDS] for row in rows]).reshape(-1,len(FIELDS))

def scalar_geometry(theta,rig):
    # Solve |D+c e(psi)-A-a e(theta)|^2=b^2 as one trigonometric equation.
    a,b,c=rig.lengths
    B=np.asarray(rig.anchor)+a*np.array([np.cos(theta),np.sin(theta)])
    w=np.asarray(rig.pivot)-B; d=np.linalg.norm(w)
    cosine=(b*b-d*d-c*c)/(2*c*d)
    if not -1<cosine<1: raise ValueError('independent scalar chart boundary')
    psi=np.arctan2(w[1],w[0])+rig.sign*np.arccos(cosine)
    C=np.asarray(rig.pivot)+c*np.array([np.cos(psi),np.sin(psi)])
    B1=a*np.array([-np.sin(theta),np.cos(theta)]); B2=-(B-rig.anchor)
    C1=c*np.array([-np.sin(psi),np.cos(psi)]); C2=-(C-rig.pivot)
    link=C-B
    first=(link@B1)/(link@C1)
    speed=C1*first-B1
    second=(link@B2-(link@C2)*first*first-speed@speed)/(link@C1)
    return np.r_[B,C],np.r_[B1,C1*first],psi,first,second

def reference(rig,rtol,atol):
    a,b,c=rig.lengths; mB,mC=rig.masses
    def ode(t,y):
        theta,omega=y
        _,_,psi,first,second=scalar_geometry(theta,rig)
        inertia=mB*a*a+mC*c*c*first*first
        inertia_derivative=2*mC*c*c*first*second
        potential_derivative=rig.gravity*(mB*a*np.cos(theta)+mC*c*np.cos(psi)*first)
        generalized_force=-rig.drive*np.sin(rig.frequency*t)*c*np.sin(psi)*first
        acceleration=(generalized_force-potential_derivative-.5*inertia_derivative*omega*omega)/inertia
        return [omega,acceleration]
    result=solve_ivp(ode,[0,rig.duration],[rig.angle,rig.speed],method='Radau',rtol=rtol,atol=atol,dense_output=True)
    assert result.success
    return result

def audited_run(rig,method,initial=None,backward=False):
    count=Counter(); times=[]; values=[]
    old={key:getattr(rig,key) for key in ('force','jac','rods')}
    original_solve=np.linalg.solve
    def force(t):
        count['force']+=1; times.append(float(t)); result=old['force'](t); values.append(result.tolist())
        expected=[0,-rig.gravity*rig.masses[0],rig.drive*math.sin(rig.frequency*t),-rig.gravity*rig.masses[1]]
        assert np.array_equal(result,expected)
        return result
    def jac(q): count['jacobian']+=1; return old['jac'](q)
    def rods(q): count['rods']+=1; return old['rods'](q)
    def solve(a,b): count['solve']+=1; return original_solve(a,b)
    rig.force,rig.jac,rig.rods=force,jac,rods
    np.linalg.solve=solve
    try: rows,info=simulate(rig,method,initial,backward=backward,audit=True)
    finally:
        np.linalg.solve=original_solve
        for key,value in old.items(): setattr(rig,key,value)
    assert count['force']==info['force']
    assert count['jacobian']==info['jacobian']+info['diagnostic_jacobians']
    assert count['solve']==info['solve']+info['initialization_solves']
    assert count['rods']==info['constraint']+count['jacobian']+info['diagnostic_lengths']
    assert info['cost']==sum(info[k] for k in ('force','constraint','jacobian','solve'))
    return rows,info,{'actual_calls':dict(count),'force_times':times,'force_values':values}

def diagnostics(a,rig):
    if not len(a): return {}
    t=a[:,0]; q=a[:,1:5]; v=a[:,5:9]
    rods=np.stack([q[:,:2]-rig.anchor,q[:,2:]-q[:,:2],q[:,2:]-rig.pivot],axis=1)
    speeds=np.stack([v[:,:2],v[:,2:]-v[:,:2],v[:,2:]],axis=1)
    lengths=np.sqrt(np.sum(rods**2,axis=2))
    error=np.max(np.abs(lengths-np.asarray(rig.lengths)),axis=1)
    radial=np.max(np.abs(np.sum(rods*speeds,axis=2))/lengths,axis=1)
    energy=.5*np.sum(v*v*np.repeat(rig.masses,2),axis=1)+rig.gravity*(rig.masses[0]*q[:,1]+rig.masses[1]*q[:,3])
    power=rig.drive*np.sin(rig.frequency*t)*v[:,2]
    work=np.r_[0,np.cumsum(np.diff(t)*(power[1:]+power[:-1])/2)]
    balance=energy-energy[0]-work
    axis=np.asarray(rig.pivot)-q[:,:2]; link=q[:,2:]-q[:,:2]
    orientation=(axis[:,0]*link[:,1]-axis[:,1]*link[:,0])/(np.linalg.norm(axis,axis=1)*rig.lengths[1])
    assert np.all(orientation*rig.sign>0)
    return {'max_length_m':float(max(error)),'max_radial_m_s':float(max(radial)),'max_balance_J':float(max(abs(balance))),
            'terminal_work_J':float(work[-1]),'terminal_energy_J':float(energy[-1]),'min_signed_orientation':float(min(orientation*rig.sign))}

author=list(csv.DictReader((HERE/'composition/regular.csv').open()))
registry={}; traces={}; audit=[]; oracle=[]
for sign,drive in [(-1,0.),(1,0.),(1,2.)]:
    base=Rig(sign=sign,drive=drive)
    ref=reference(base,8e-12,8e-14); refined=reference(base,5e-13,5e-15)
    target=scalar_geometry(float(refined.y[0,-1]),base)[0]
    gap=float(np.linalg.norm(target-scalar_geometry(float(ref.y[0,-1]),base)[0]))
    oracle.append({'sign':sign,'drive':drive,'method':'independent scalar closure + Lagrange/Radau','tolerances':[[8e-12,8e-14],[5e-13,5e-15]],
                   'endpoint':target.tolist(),'refinement_gap_m':gap,'nfev':[ref.nfev,refined.nfev]})
    for tol in (1e-12,1e-8):
        for method,cost in [('rattle',2),('rk4',4),('triple',6)]:
            for budget in (120,240,480,960):
                rig=Rig(sign=sign,drive=drive,tolerance=tol,steps=budget//cost)
                forward,info,events=audited_run(rig,method)
                assert info['status']=='ok' and info['force']==budget
                f=raw(forward); terminal=(f[-1,1:5],f[-1,5:9])
                backward,backinfo,backevents=audited_run(rig,method,terminal,backward=True)
                b=raw(backward)
                assert backinfo['status']=='ok' and backinfo['force']==budget and backinfo['initialization_solves']==0
                # The backward call uses unchanged terminal velocities and physically descending timestamps.
                assert np.array_equal(b[0,5:9],f[-1,5:9]) and np.all(np.diff(b[:,0])<0)
                diag=diagnostics(f,rig); backdiag=diagnostics(b,rig)
                endpoint=float(np.linalg.norm(f[-1,1:5]-target))
                mirror=np.linalg.norm(f[::-1,1:]-b[:,1:],axis=1)
                key=f's{sign}_d{drive}_tol{tol}_{method}_b{budget}'
                traces[key+'_f']=f; traces[key+'_b']=b
                expected=next(r for r in author if int(r['sign'])==sign and float(r['drive'])==drive and float(r['tolerance'])==tol and r['method']==method and int(r['requested_force'])==budget)
                for name in ('max_length_m','max_radial_m_s','max_balance_J'):
                    assert abs(diag[name]-float(expected[name])) < 1e-12
                assert abs(endpoint-float(expected['endpoint_m']))<3e-12
                assert abs(float(mirror[-1])-float(expected['return_norm_m']))<1e-12
                row={'key':key,'sign':sign,'drive':drive,'tolerance':tol,'method':method,'budget':budget,'endpoint_m':endpoint,
                     'endpoint_difference_from_author_oracle_m':endpoint-float(expected['endpoint_m']),
                     'max_physical_position_deviation_m':float(max(np.linalg.norm(f[:,1:5]-np.asarray([scalar_geometry(float(refined.sol(t)[0]),rig)[0] for t in f[:,0]]),axis=1))),
                     **diag,'return_norm_m':float(mirror[-1]),'mirrored_max_phase_m':float(max(mirror)),
                     'forward_counts':info,'reverse_counts':backinfo,'forward_audit':events,'reverse_audit':backevents,'reverse_diagnostics':backdiag}
                registry[sign,drive,tol,method,budget]=row; audit.append(row)
    print('regular case complete',sign,drive,'oracle gap',gap,flush=True)
save('oracle.json',oracle)
save('regular-audit.json',audit)
stress=[]
for eps in (1e-2,1e-5,0.):
    for method in ('rattle','rk4','triple'):
        rig=Rig(pivot=(3-eps,0.),lengths=(1.,1.,1.),angle=0.,steps=20)
        rows,info,events=audited_run(rig,method)
        a=raw(rows); traces[f'stress_{eps}_{method}']=a
        assert info['status']=='failed'
        stress.append({'epsilon':eps,'method':method,'outcome':info,'audit':events,'accepted_rows':len(a),'diagnostics':diagnostics(a,rig)})
save('stress-audit.json',stress)

# Analytic discrete and physical control: no author's chart/oracle is called for expectations.
a=1/(2-np.cbrt(2)); weights=[a,1-2*a,a]
controls=[]
for n in (10,20,40):
    for method in ('rattle','triple'):
        rig=Rig(pivot=(2.,0.),lengths=(1.,2.,1.),angle=.65,speed=.9,gravity=0.,duration=.8,steps=n,tolerance=1e-14)
        rows,info,events=audited_run(rig,method); states=raw(rows)
        assert info['status']=='ok'
        stage_weights=weights if method=='triple' else [1]
        increment=sum(np.arcsin(w*rig.duration/n*rig.speed) for w in stage_weights)
        discrete_theta=rig.angle+np.arange(n+1)*increment
        true_theta=rig.angle+rig.speed*states[:,0]
        def orbit(theta):
            r=np.column_stack([np.cos(theta),np.sin(theta)])
            vel=rig.speed*np.column_stack([-np.sin(theta),np.cos(theta)])
            return np.column_stack([r,r+[2,0],vel,vel])
        discrete_error=float(np.max(np.abs(states[:,1:]-orbit(discrete_theta))))
        physical_error=float(np.linalg.norm(states[-1,1:5]-orbit(true_theta)[-1,:4]))
        assert discrete_error<2e-10
        controls.append({'steps':n,'method':method,'exact_discrete_increment_rad':float(increment),'max_discrete_state_difference':discrete_error,
                         'physical_endpoint_error_m':physical_error,'outcome':info})
        traces[f'analytic_{method}_{n}']=states
rig=Rig(steps=1,max_iterations=1)
rows,info,events=audited_run(rig,'triple')
assert info['status']=='failed' and len(rows)==1 and info['force']==1 and info['substeps_completed']==0 and info['failed_substage']==1
assert info['failure_time']>info['failure_macro_endpoint']
save('analytic-and-failure-controls.json',{'analytic':controls,'forced_failure':{'outcome':info,'audit':events,'accepted_rows':len(rows)},
    'derivation':'On the force-free parallelogram each point rotates on a unit circle at constant omega. RATTLE projection gives sin(delta)=h*omega and preserves the tangential speed; the symmetric composition sums the three signed asin increments. The continuous physical angle is theta0+omega*t.'})
np.savez_compressed(HERE/'raw-trajectories.npz',**traces)
orders=[]; improvements=[]
for sign,drive in [(-1,0.),(1,0.),(1,2.)]:
    for tol in (1e-12,1e-8):
        for method in ('rattle','rk4','triple'):
            for coarse,fine in [(120,240),(240,480),(480,960)]:
                ratio=registry[sign,drive,tol,method,coarse]['endpoint_m']/registry[sign,drive,tol,method,fine]['endpoint_m']
                orders.append({'sign':sign,'drive':drive,'tolerance':tol,'method':method,'fine_budget':fine,'order':float(np.log2(ratio))})
    for budget in (120,240,480,960):
        errors={method:registry[sign,drive,1e-12,method,budget]['endpoint_m'] for method in ('rattle','rk4','triple')}
        improvements.append({'sign':sign,'drive':drive,'budget':budget,'errors':errors,'triple_beats_rattle':errors['triple']<errors['rattle'],'rk4_beats_triple':errors['rk4']<errors['triple']})
save('orders-and-comparisons.json',{'orders':orders,'matched':improvements})
clocks=[r for r in audit if r['method']=='triple' and r['drive']==2 and r['budget']==120 and r['tolerance']==1e-12][0]
summary={'regular_forward_reverse_pairs':len(audit),'stress_attempts':len(stress),'stress_failures':sum(r['outcome']['status']=='failed' for r in stress),
         'all_actual_operation_counters_matched':True,'tight_finest_composition_orders':[r['order'] for r in orders if r['method']=='triple' and r['tolerance']==1e-12 and r['fine_budget']==960],
         'loose_negative_branch_finest_composition_order':next(r['order'] for r in orders if r['method']=='triple' and r['tolerance']==1e-8 and r['fine_budget']==960 and r['sign']==-1),
         'triple_beats_rattle_tight_pairs':sum(r['triple_beats_rattle'] for r in improvements),'rk4_beats_triple_tight_pairs':sum(r['rk4_beats_triple'] for r in improvements),
         'independent_oracle_max_refinement_gap_m':max(r['refinement_gap_m'] for r in oracle),
         'max_endpoint_error_difference_from_author_reference_m':max(abs(r['endpoint_difference_from_author_oracle_m']) for r in audit),
         'actual_driven_triple_clock_range':[min(clocks['forward_audit']['force_times']),max(clocks['forward_audit']['force_times'])],
         'actual_driven_triple_reverse_clock_range':[min(clocks['reverse_audit']['force_times']),max(clocks['reverse_audit']['force_times'])],
         'analytic_discrete_max_difference':max(r['max_discrete_state_difference'] for r in controls),
         'raw_fields':list(FIELDS),'raw_trajectory_sha256':hashlib.sha256((HERE/'raw-trajectories.npz').read_bytes()).hexdigest(),'verdict':'pass'}
save('independent-summary.json',summary)
print(json.dumps(summary,indent=2),flush=True)
