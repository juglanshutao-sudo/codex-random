"""Independent B V3 check: analytic row/null spaces and complex 80-digit FK.
References use scalar complex exponentials and a 2x2 Gram eigensystem/cross
product, not the production FK/Jacobian/SVD routine. Actual SVD/FK/joint-chain
calls are instrumented independently. Includes reachable no-action and skipped
budget boundaries plus physical unit and fixed-measurement-offset tests.
"""
from pathlib import Path
from contextlib import contextmanager
import csv,json,math
import numpy as np
import mpmath as mp
import singularity_route.model as model
import singularity_route.control as ctl
import singularity_route.escape as esc
from singularity_route.control import Arm,METHODS
from singularity_route.escape import Policy
E=Path(__file__).parent
winners=json.loads(Path('evidence/study/selected.json').read_text())

def exact_fk(lengths,q):
    theta=mp.mpf(0); z=mp.mpc(0)
    for l,a in zip(lengths,q):
        theta+=mp.mpf(float(a));z+=mp.mpf(float(l))*mp.exp(1j*theta)
    return mp.matrix([z.real,z.imag])

def exact_j(lengths,q):
    terms=[];theta=mp.mpf(0)
    for l,a in zip(lengths,q):theta+=mp.mpf(float(a));terms.append(mp.mpf(float(l))*mp.exp(1j*theta))
    return mp.matrix([[-sum(terms[j:]).imag for j in range(3)],[sum(terms[j:]).real for j in range(3)]])

def exact_projector(lengths,q):
    J=exact_j(lengths,q);G=J*J.T
    disc=mp.sqrt((G[0,0]-G[1,1])**2+4*G[0,1]**2)
    hi=(mp.trace(G)+disc)/2 if hasattr(mp,'trace') else (G[0,0]+G[1,1]+disc)/2
    # stable smaller eigenvalue via determinant, avoiding cancellation.
    lo=(G[0,0]*G[1,1]-G[0,1]**2)/hi
    if lo>mp.mpf('1e-20')*hi:
        n=mp.matrix([J[0,1]*J[1,2]-J[0,2]*J[1,1],J[0,2]*J[1,0]-J[0,0]*J[1,2],J[0,0]*J[1,1]-J[0,1]*J[1,0]])
        P=n*n.T/mp.fdot(n,n)
    else:
        if G[0,1]:w=mp.matrix([G[0,1],hi-G[0,0]])
        else:w=mp.matrix([1,0] if G[0,0]>G[1,1] else [0,1])
        r=J.T*w;P=mp.eye(3)-r*r.T/mp.fdot(r,r)
    return np.array(P.tolist(),float)

def dist(a,b):return float(mp.sqrt(sum((a[i]-mp.mpf(float(b[i])))**2 for i in range(2))))

@contextmanager
def instrument():
    original=(ctl.fk,esc.fk,ctl.jacobian,np.linalg.svd,model.joints)
    counts={'base_fk':0,'extra_fk':0,'jacobian':0,'svd':0,'joint_chain':0}
    def base(*a,**kw):counts['base_fk']+=1;return original[0](*a,**kw)
    def extra(*a,**kw):counts['extra_fk']+=1;return original[1](*a,**kw)
    def jac(*a,**kw):counts['jacobian']+=1;return original[2](*a,**kw)
    def svd(*a,**kw):counts['svd']+=1;return original[3](*a,**kw)
    def chain(*a,**kw):counts['joint_chain']+=1;return original[4](*a,**kw)
    ctl.fk,esc.fk,ctl.jacobian,np.linalg.svd,model.joints=base,extra,jac,svd,chain
    try:yield counts
    finally:ctl.fk,esc.fk,ctl.jacobian,np.linalg.svd,model.joints=original

def dump_trace(name,rows):
    with (E/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

candidate_checks=0; max_geometry_gap=0.;all_records=[]
def audit(label,arm,path,method,policy,noise=None,save=False):
    global candidate_checks,max_geometry_gap
    path=np.asarray(path,float);noise=np.zeros_like(path) if noise is None else np.asarray(noise,float)
    with instrument() as counts:rows=ctl.track(arm,path,method,*winners[method],noise=noise,policy=policy)
    n=len(rows);extra=sum(r['comparison_fk']+r['probe_fk'] for r in rows)
    assert counts==dict(base_fk=2*n,extra_fk=extra,jacobian=n,svd=n,joint_chain=3*n+extra),counts
    q=arm.q0.copy();prev=np.zeros(3);left=policy.budget; accepted_distances=[]
    with mp.workdps(80):
        for i,row in enumerate(rows):
            start=exact_fk(arm.lengths,q);target=path[i+1]-noise[i]
            current=dist(start,target)
            qnext=np.array([row[f'q{j}'] for j in (1,2,3)])
            vel=np.array([row[f'vel{j}'] for j in (1,2,3)])
            cmd=np.array([row[f'cmd{j}'] for j in (1,2,3)])
            base=np.array([row[f'base_vel{j}'] for j in (1,2,3)])
            clipped=np.clip(cmd,np.maximum(-arm.speed,(arm.lower-q)/arm.dt),np.minimum(arm.speed,(arm.upper-q)/arm.dt))
            np.testing.assert_allclose(base,clipped,atol=1e-15,rtol=0)
            np.testing.assert_allclose(qnext,q+arm.dt*vel,atol=2e-15,rtol=0)
            assert np.all(abs(vel)<=arm.speed+2e-14) and np.all(qnext>=arm.lower-1e-15) and np.all(qnext<=arm.upper+1e-15)
            np.testing.assert_allclose([row[f'acc{j}'] for j in (1,2,3)],(vel-prev)/arm.dt,atol=3e-14,rtol=0)
            endpoint=exact_fk(arm.lengths,qnext)
            gap=max(abs(float(endpoint[0])-row['x']),abs(float(endpoint[1])-row['y']),abs(dist(endpoint,path[i+1])-row['error_m']))
            max_geometry_gap=max(max_geometry_gap,gap);assert gap<3e-15
            assert abs(current-row['current_distance'])<3e-15
            trigger=current>1e-6*sum(arm.lengths) and max(abs(arm.dt*base))<=1e-10
            assert bool(row['stationary'])==trigger
            trials=json.loads(row['candidates_json']);assert len(trials)==row['attempts']
            assert row['attempts']==row['skips']+row['probe_fk']
            assert row['rejected']==row['probe_fk']-row['accepted']
            assert row['extra_svd']==0
            if row['attempts']:
                assert trigger and policy.mode=='poll' and row['attempts']==min(6,left)
                P=exact_projector(arm.lengths,q)
                nominal=np.clip(q+arm.dt*base,arm.lower,arm.upper)
                baseline=dist(exact_fk(arm.lengths,nominal),target)
                assert abs(baseline-row['baseline_distance'])<3e-15
                valid=[]
                for j,tr in enumerate(trials):
                    sign=1 if j%2==0 else -1;axis=j//2;assert tr['direction']==sign*(axis+1)
                    direction=sign*P[:,axis];norm=max(abs(direction))
                    if norm<=1e-12:assert tr['status']=='zero_direction';continue
                    step=np.clip(policy.step_rad*direction/norm,np.maximum(-arm.speed*arm.dt,arm.lower-q),np.minimum(arm.speed*arm.dt,arm.upper-q))
                    if not np.any(step):assert tr['status']=='blocked';continue
                    assert tr['status']=='evaluated'
                    np.testing.assert_allclose(tr['step'],step,atol=2e-12,rtol=0)
                    actualstep=np.array(tr['step'])
                    finite_error=dist(exact_fk(arm.lengths,np.clip(q+actualstep,arm.lower,arm.upper)),target)
                    assert abs(finite_error-tr['distance'])<3e-15
                    valid.append((finite_error,tr));candidate_checks+=1
                best=min([min(current,baseline)-1e-12*sum(arm.lengths)]+[v[0] for v in valid])
                eligible=[v for v in valid if v[0]<min(current,baseline)-1e-12*sum(arm.lengths)-3e-15]
                if row['accepted']:
                    chosen=next(v for v in valid if v[1]['direction']==row['direction'])
                    assert chosen[0]<min(current,baseline)-1e-12*sum(arm.lengths)+3e-15
                    assert abs(chosen[0]-best)<6e-15
                    np.testing.assert_allclose(arm.dt*vel,chosen[1]['step'],atol=2e-15,rtol=0)
                    accepted_distances.append(dict(step=i+1,current=current,baseline=baseline,chosen=chosen[0]))
                else:assert not eligible
            left-=row['attempts'];assert left==row['budget_left'] and left>=0
            q=qnext;prev=vel
    rec=dict(case=label,method=method,mode=policy.mode,policy_budget=policy.budget,steps=n,counts=counts,
             attempts=sum(r['attempts'] for r in rows),skips=sum(r['skips'] for r in rows),accepted=sum(r['accepted'] for r in rows),
             final_m=rows[-1]['error_m'],maximum_error_m=max(r['error_m'] for r in rows),
             rms_m=float(np.sqrt(np.mean([r['error_m']**2 for r in rows]))),
             peak_velocity=max(abs(r[f'vel{j}']) for r in rows for j in (1,2,3)),
             peak_acceleration=max(abs(r[f'acc{j}']) for r in rows for j in (1,2,3)),accepted_distances=accepted_distances)
    all_records.append(rec);print(json.dumps({k:v for k,v in rec.items() if k!='accepted_distances'}),flush=True)
    if save:dump_trace(label+'-'+method+'-'+policy.mode,rows)
    return rows,rec

# Complete frozen 30-case method/mode matrix, independently instrumented.
for label in ('known','rotated','outward','tight','ordinary'):
    folder=E/'escape'/label;arm=Arm(**json.loads((folder/'arm.json').read_text()))
    path=np.array([[float(v['x']),float(v['y'])] for v in csv.DictReader((folder/'path.csv').open())])
    for method in METHODS:
        for mode in ('observe','poll'):audit(label,arm,path,method,Policy(mode))

# Reachable target above the trigger threshold but much smaller than fixed poll size.
arm=Arm([.5,.3,.2],[0,0,0],[-math.pi]*3,[math.pi]*3,[2]*3,.05)
radius=.99999;path=np.array([[1.,0]]+[[radius,0]]*20)
with mp.workdps(80):
    alpha=mp.acos(mp.mpf(radius)); witness=[-float(alpha),2*float(alpha),0.]
    witness_residual=dist(exact_fk(arm.lengths,witness),[radius,0]);assert witness_residual<1e-18
assert all(arm.lower<=witness) and all(arm.upper>=witness)
(E/'small-inward-arm.json').write_text(json.dumps({k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in vars(arm).items()},indent=2)+'\n')
with (E/'small-inward-path.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(['x','y']);w.writerows(path)
(E/'poll.json').write_text(json.dumps(dict(mode='poll',step_rad=.05,budget=12),indent=2)+'\n')
small=[]
for method in METHODS:
    rows,r=audit('small-inward-reachable',arm,path,method,Policy(),save=True)
    assert r['accepted']==0 and r['attempts']==12 and r['skips']==0 and r['peak_velocity']==0
    assert all(row['error_m']==rows[0]['error_m'] for row in rows)
    assert rows[-1]['decision']=='budget_exhausted';small.append(r)

# Two null-projector zero columns consume a partial budget without candidate FK.
q=np.array([0.,math.pi/2,0.]); limited=Arm([.5,.3,.2],q,q-1,q,[2]*3,.05)
with mp.workdps(80):
    start=np.array(list(exact_fk(limited.lengths,q)),float);J=np.array(exact_j(limited.lengths,q).tolist(),float)
path=np.vstack([start,np.tile(start+.01*(J@np.ones(3)),(20,1))])
for method in METHODS:
    rows,r=audit('zero-direction-budget',limited,path,method,Policy(budget=2),save=True)
    assert r['attempts']==2 and r['skips']==2 and r['accepted']==0 and r['counts']['extra_fk']==1

# Fixed radial measurement offset and unequal velocity boxes; compare metres/mm.
arm=Arm([.5,.3,.2],[0,0,0],[-math.pi]*3,[math.pi]*3,[.7,1.1,1.6],.05)
path=np.array([[1.,0]]+[[.95,0]]*20);noise=np.tile([-.002,0.],(21,1))
unit=[]
for method in METHODS:
    rows,r=audit('fixed-offset',arm,path,method,Policy(),noise=noise,save=True)
    other=Arm(1000*arm.lengths,arm.q0,arm.lower,arm.upper,arm.speed,arm.dt)
    scaled=ctl.track(other,1000*path,method,winners[method][0]*1000,winners[method][1]*1000,
                     noise=1000*noise,policy=Policy())
    difference=max(abs(a[f'q{j}']-b[f'q{j}']) for a,b in zip(rows,scaled) for j in (1,2,3))
    assert difference<2e-8
    for a,b in zip(rows,scaled):assert abs(a['error_m']-b['error_m']/1000)<2e-10
    unit.append(dict(method=method,max_joint_difference=difference))

invalid=0
for values in ({'mode':'bogus'},{'budget':-1},{'budget':True},{'step_rad':float('nan')}):
    try:Policy(**values)
    except ValueError:invalid+=1
    else:raise AssertionError(values)
(E/'invalid-policy.json').write_text('{"mode":"poll","step_rad":0.05,"budget":-1}\n')
result=dict(independent_candidate_checks=candidate_checks,maximum_geometry_gap_m=max_geometry_gap,records=all_records,
            small_inward=dict(radius=radius,witness=witness,witness_residual_m=witness_residual,all_three_no_action=True),
            units_with_fixed_measurement_offset=unit,invalid_policy_rejections=invalid,all_passed=True)
(E/'independent-poll-results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2))
