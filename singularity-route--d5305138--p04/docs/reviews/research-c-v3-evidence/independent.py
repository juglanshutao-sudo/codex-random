"""C-authored kinematic, tuner, raw-trajectory, poll-candidate and cost audit.

Production track is the algorithm under test. Production case() supplies frozen
input arrays only; their geometry/path definitions are separately checked below.
No production metrics/tuner/escape summary function or A/B script is imported.
"""
from pathlib import Path
from collections import Counter
from itertools import product
import sys,json,csv,math,hashlib
import numpy as np

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
sys.path.insert(0,str(PROJECT))
import singularity_route.control as control
import singularity_route.escape as escape
from singularity_route.study import case as frozen_input

METHODS=('pinv','fixed-dls','adaptive-dls')
def save(name,obj): (HERE/name).write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
def sha(a): return hashlib.sha256(np.asarray(a,dtype='<f8').tobytes()).hexdigest()
def geometry(lengths,q):
    rotation=complex(1,0); vectors=[]
    for length,angle in zip(lengths,q):
        rotation*=complex(math.cos(float(angle)),math.sin(float(angle)))
        vectors.append(float(length)*rotation)
    endpoint=sum(vectors)
    jac=np.empty((2,3))
    for j in range(3):
        derivative=1j*sum(vectors[j:]); jac[:,j]=[derivative.real,derivative.imag]
    return np.asarray([endpoint.real,endpoint.imag]),jac

def measured_run(arm,path,method,params,noise=None,policy=None):
    counts=Counter(); old_fk=control.fk; old_probe=escape.fk; old_jac=control.jacobian; old_svd=np.linalg.svd
    def fk(*a): counts['base_fk']+=1; return old_fk(*a)
    def probe(*a): counts['extra_fk']+=1; return old_probe(*a)
    def jac(*a): counts['jacobian']+=1; return old_jac(*a)
    def svd(*a,**kw): counts['svd']+=1; return old_svd(*a,**kw)
    control.fk=fk; escape.fk=probe; control.jacobian=jac; np.linalg.svd=svd
    try: rows=control.track(arm,path,method,*params,noise=noise,policy=policy)
    finally: control.fk=old_fk; escape.fk=old_probe; control.jacobian=old_jac; np.linalg.svd=old_svd
    assert counts['base_fk']==2*len(rows) and counts['svd']==len(rows) and counts['jacobian']==len(rows)
    if policy:
        assert counts['extra_fk']==sum(r['probe_fk']+r['comparison_fk'] for r in rows)
        assert not any(r['extra_svd'] for r in rows)
    else: assert counts['extra_fk']==0
    return rows,dict(counts)

def calculate(arm,path,rows,noise=None):
    path=np.asarray(path); noise=np.zeros_like(path) if noise is None else noise
    q=np.vstack([arm.q0,[[r[f'q{j}'] for j in (1,2,3)] for r in rows]])
    positions=np.asarray([geometry(arm.lengths,v)[0] for v in q])
    velocity=np.diff(q,axis=0)/arm.dt
    acceleration=np.diff(np.vstack([np.zeros(3),velocity]),axis=0)/arm.dt
    errors=np.linalg.norm(positions[1:]-path[1:],axis=1)
    arc=np.linalg.norm(np.diff(positions,axis=0),axis=1)
    target_arc=np.linalg.norm(np.diff(path,axis=0),axis=1)
    saturation=[]
    for i,row in enumerate(rows):
        recorded_q=np.asarray([row[f'q{j}'] for j in (1,2,3)])
        recorded_v=np.asarray([row[f'vel{j}'] for j in (1,2,3)])
        recorded_a=np.asarray([row[f'acc{j}'] for j in (1,2,3)])
        command=np.asarray([row[f'cmd{j}'] for j in (1,2,3)])
        baseline=np.asarray([row.get(f'base_vel{j}',row[f'vel{j}']) for j in (1,2,3)])
        assert np.max(abs(velocity[i]-recorded_v))<1e-12
        assert np.max(abs(acceleration[i]-recorded_a))<5e-10
        assert abs(errors[i]-row['error_m'])<1e-12
        assert np.max(abs(positions[i+1]-[row['x'],row['y']]))<1e-12
        assert np.all(recorded_q>=arm.lower-1e-14) and np.all(recorded_q<=arm.upper+1e-14)
        assert np.all(abs(velocity[i])<=arm.speed+1e-12)
        start,J=geometry(arm.lengths,q[i]); request=(path[i+1]-path[i])/arm.dt+5*(path[i]-start-noise[i])
        linear=np.linalg.norm(J@velocity[i]-request)
        actual=np.linalg.norm((positions[i+1]-positions[i])/arm.dt-request)
        remainder=np.linalg.norm(positions[i+1]-positions[i]-arm.dt*(J@velocity[i]))
        assert abs(linear-row['linear_residual_mps'])<1e-11
        assert abs(actual-row['actual_residual_mps'])<1e-11
        assert abs(remainder-row['integration_residual_m'])<1e-12
        saturation.append(int(np.any(abs(command-baseline)>1e-10)))
        assert saturation[-1]==row['saturated']
    total_reference=float(sum(target_arc))
    return {'rms_m':float(np.sqrt(np.mean(errors**2))),'final_m':float(errors[-1]),'max_error_m':float(max(errors)),
            'peak_rad_s2':float(np.max(abs(acceleration))),'peak_velocity':float(np.max(abs(velocity))),
            'travel_ratio':float(sum(arc)/total_reference) if total_reference else None,
            'saturated_fraction':float(np.mean(saturation)),'executed_rad':float(np.sum(np.linalg.norm(velocity,axis=1))*arm.dt),
            'nonzero_motion_intervals':int(np.sum(np.max(abs(velocity),axis=1)>1e-12)),
            'active_adaptive_damping_steps':int(sum(r['damping']>0 for r in rows))},q,positions,velocity,acceleration

def check_inputs(group,clearance,dt,sd,holdout):
    arm,path,noise=frozen_input(group,clearance,dt,sd,holdout)
    start,_=geometry(arm.lengths,arm.q0)
    t=np.linspace(0,1,round(2/dt)+1); direction=-1 if holdout else 1
    if group=='far':
        expected=np.column_stack([start[0]+.035*(np.cos(2*np.pi*t)-1),start[1]+direction*.035*np.sin(2*np.pi*t)])
    else:
        radial=np.linalg.norm(start)+(1-clearance-np.linalg.norm(start))*np.sin(np.pi*t)**(4 if holdout else 2)
        angle=np.arctan2(start[1],start[0])+direction*.08*np.sin(2*np.pi*t)
        expected=radial[:,None]*np.column_stack([np.cos(angle),np.sin(angle)])
    assert np.max(abs(path-expected))<1e-14
    expected_noise=np.random.default_rng(2602 if holdout else 1701).normal(0,sd,path.shape)
    assert np.array_equal(noise,expected_noise)
    return arm,path,noise

raw={}; legacy=[]; train_scores={}; chosen={'pinv':[0.,.14]}; input_records=[]
def legacy_case(group,clearance,dt,sd,held,method,params,tag):
    arm,path,noise=check_inputs(group,clearance,dt,sd,held)
    rows,counts=measured_run(arm,path,method,params,noise=noise)
    values,q,pos,vel,acc=calculate(arm,path,rows,noise)
    raw[tag]=np.column_stack([np.arange(len(q))*dt,q,pos,path,noise])
    signature={'path_sha256':sha(path),'noise_sha256':sha(noise),'q0':arm.q0.tolist(),'speed':arm.speed.tolist(),'lower':arm.lower.tolist(),'upper':arm.upper.tolist(),'dt':dt}
    metadata={'holdout':held,'group':group,'clearance':clearance,'dt':dt,'noise_sd':sd,'method':method,'parameters':list(params),'tag':tag,'inputs':signature,'actual_cost':counts,**values}
    legacy.append(metadata); input_records.append({'tag':tag,**signature,'holdout':held})
    return values

for method,grid in [('fixed-dls',[(a,.14) for a in (.002,.008,.025,.05,.09,.15)]),('adaptive-dls',list(product((.025,.075,.15),(.05,.14))))]:
    scores=[]
    for candidate,params in enumerate(grid):
        values=[]
        for (group,clearance),sd in product([('near',.004),('near',.016),('far',0.)],(0.,.0004)):
            tag=f'cal_{method}_{candidate}_{group}_{clearance}_{sd}'
            values.append(legacy_case(group,clearance,.02,sd,False,method,params,tag))
        scores.append({'parameters':list(params),'rms_m':float(np.mean([r['rms_m'] for r in values])),'peak_rad_s2':float(np.mean([r['peak_rad_s2'] for r in values]))})
    ceiling=1.1*min(r['rms_m'] for r in scores)+1e-5
    eligible=[i for i,r in enumerate(scores) if r['rms_m']<=ceiling]
    winner=sorted(eligible,key=lambda i:(scores[i]['peak_rad_s2'],i))[0]
    chosen[method]=scores[winner]['parameters']
    train_scores[method]={'scores':scores,'rms_ceiling':ceiling,'eligible_indices':eligible,'winner_index':winner}
assert chosen==json.loads((HERE/'study/selected.json').read_text())
save('independent-tuner.json',{'selected_before_holdout_execution':chosen,'families':train_scores})
for method,params in chosen.items():
    for (group,clearance),dt,sd in product([('near',.001),('near',.009),('far',0.),('unreachable',-.025)],(.01,.025),(0.,.0004)):
        tag=f'hold_{method}_{group}_{clearance}_{dt}_{sd}'
        legacy_case(group,clearance,dt,sd,True,method,params,tag)

# Match all producer metrics independently; no summary function is trusted.
for r in legacy:
    table='holdout' if r['holdout'] else 'calibration'
    candidates=list(csv.DictReader((HERE/'study'/f'{table}.csv').open()))
    a=next(v for v in candidates if v['method']==r['method'] and v['group']==r['group'] and float(v['clearance'])==r['clearance'] and float(v['dt'])==r['dt'] and float(v['noise_sd'])==r['noise_sd'] and float(v['amplitude'])==r['parameters'][0] and float(v['threshold'])==r['parameters'][1])
    for field in ('rms_m','peak_rad_s2','travel_ratio','saturated_fraction'):
        assert abs(r[field]-float(a[field]))<1e-9,(table,r['tag'],field)
groups={}
for group in ('near','far','unreachable'):
    groups[group]={}
    for method in METHODS:
        subset=[r for r in legacy if r['holdout'] and r['group']==group and r['method']==method]
        groups[group][method]={k:float(np.mean([r[k] for r in subset])) for k in ('rms_m','peak_rad_s2','travel_ratio','saturated_fraction')}
train_hashes={r['inputs']['path_sha256'] for r in legacy if not r['holdout']}
hold_hashes={r['inputs']['path_sha256'] for r in legacy if r['holdout']}
assert not (train_hashes&hold_hashes)
for group,clearance,dt,sd in product(('near','far','unreachable'),(.001,.009,0.,-.025),(.01,.025),(0.,.0004)):
    subset=[r for r in legacy if r['holdout'] and (r['group'],r['clearance'],r['dt'],r['noise_sd'])==(group,clearance,dt,sd)]
    if subset: assert len({json.dumps(r['inputs'],sort_keys=True) for r in subset})==1
save('legacy-raw-audit.json',legacy)
save('input-isolation.json',{'calibration_unique_path_hashes':sorted(train_hashes),'holdout_unique_path_hashes':sorted(hold_hashes),'intersection_empty':True,'per_method_shared_inputs_verified':True,'records':input_records})
print('legacy complete',len(legacy),flush=True)

def poll_audit(arm,path,rows,policy):
    current=np.asarray(arm.q0).copy(); remaining=policy.budget; checked=0; records=[]
    for i,row in enumerate(rows):
        start,J=geometry(arm.lengths,current); target=path[i+1]
        distance=np.linalg.norm(start-target)
        baseline=np.asarray([row[f'base_vel{j}'] for j in (1,2,3)])
        stationary=distance>1e-6*sum(arm.lengths) and np.max(abs(arm.dt*baseline))<=1e-10
        assert bool(row['stationary'])==bool(stationary)
        candidates=json.loads(row['candidates_json'])
        if stationary and policy.mode=='poll' and remaining:
            assert len(candidates)==min(6,remaining) and row['attempts']==len(candidates) and row['comparison_fk']==1
            nominal=np.clip(current+arm.dt*baseline,arm.lower,arm.upper)
            base_distance=np.linalg.norm(geometry(arm.lengths,nominal)[0]-target)
            assert abs(base_distance-row['baseline_distance'])<1e-13
            projector=np.eye(3)-np.linalg.pinv(J,rcond=1e-10)@J
            evaluated=[]; skipped=0
            for index,candidate in enumerate(candidates):
                sign=1 if index%2==0 else -1; axis=index//2
                assert candidate['direction']==sign*(axis+1)
                direction=sign*projector[:,axis]
                maximum=np.max(abs(direction))
                if candidate['status']=='zero_direction':
                    assert maximum<=1e-12; skipped+=1; continue
                step=np.clip(policy.step_rad*direction/maximum,np.maximum(-arm.speed*arm.dt,arm.lower-current),np.minimum(arm.speed*arm.dt,arm.upper-current))
                if candidate['status']=='blocked':
                    assert not np.any(step); skipped+=1; continue
                actual_step=np.asarray(candidate['step'])
                assert np.max(abs(step-actual_step))<1e-12
                q=np.clip(current+actual_step,arm.lower,arm.upper)
                result=np.linalg.norm(geometry(arm.lengths,q)[0]-target)
                assert abs(result-candidate['distance'])<1e-13
                evaluated.append((result,candidate['direction'],q))
                checked+=1
            assert len(evaluated)==row['probe_fk'] and skipped==row['skips']
            assert row['rejected']==len(evaluated)-row['accepted']
            best=min([distance,base_distance]+[v[0] for v in evaluated])
            if row['accepted']:
                assert row['chosen_distance']<min(distance,base_distance)-1e-12*sum(arm.lengths)
                chosen=next(v for v in evaluated if v[1]==row['direction'])
                assert abs(chosen[0]-best)<1e-13
                assert np.max(abs(chosen[2]-[row[f'q{j}'] for j in (1,2,3)]))<1e-13
            else:
                assert best>=min(distance,base_distance)-1e-12*sum(arm.lengths)-1e-14
            records.append({'step':i+1,'current_distance':float(distance),'baseline_distance':float(base_distance),'independent_candidate_distances':[float(v[0]) for v in evaluated],
                            'accepted':row['accepted'],'direction':row['direction'],'minimum_candidate_distance':min([float(v[0]) for v in evaluated],default=None)})
            remaining-=len(candidates)
        else:
            assert not candidates and row['attempts']==0 and row['probe_fk']==0 and row['comparison_fk']==0
        assert remaining==row['budget_left']
        current=np.asarray([row[f'q{j}'] for j in (1,2,3)])
    return {'independently_checked_candidate_FK':checked,'events':records,'remaining_budget':remaining}

paired=[]
producer=list(csv.DictReader((HERE/'escape/summary.csv').open()))
for label in ('known','rotated','outward','tight','ordinary'):
    folder=HERE/'escape'/label
    arm=control.Arm(**json.loads((folder/'arm.json').read_text()))
    path=np.asarray([[float(r['x']),float(r['y'])] for r in csv.DictReader((folder/'path.csv').open())])
    for method,mode in product(METHODS,('observe','poll')):
        policy=escape.Policy(mode=mode,step_rad=.05,budget=12)
        rows,counts=measured_run(arm,path,method,chosen[method],policy=policy)
        values,q,pos,vel,acc=calculate(arm,path,rows)
        audit=poll_audit(arm,path,rows,policy)
        totals={k:sum(r[k] for r in rows) for k in ('stationary','attempts','skips','probe_fk','comparison_fk','extra_svd','rejected','accepted')}
        totals['budget_exhausted_steps']=sum(r['decision']=='budget_exhausted' for r in rows)
        tag=f'escape_{label}_{method}_{mode}'
        raw[tag]=np.column_stack([np.arange(len(q))*arm.dt,q,pos,path,np.zeros_like(path)])
        expected=next(r for r in producer if (r['case'],r['method'],r['mode'])==(label,method,mode))
        for field in ('rms_m','final_m','peak_rad_s2','peak_velocity','executed_rad','saturated_fraction'):
            assert abs(values[field]-float(expected[field]))<1e-9
        for field,value in totals.items(): assert value==int(expected[field])
        paired.append({'case':label,'method':method,'mode':mode,'policy':{'step_rad':.05,'budget':12},'parameters':chosen[method],
                       'input_hashes':{'path':sha(path),'initial_and_limits':sha(np.r_[arm.q0,arm.lower,arm.upper,arm.speed])},
                       'actual_cost':counts,'poll_audit':audit,**totals,**values})
save('paired-raw-audit.json',paired)

# Preselected new reachable/no-action counterexample with an explicit feasible witness.
radius=.999995
arm=control.Arm([.5,.3,.2],[0.,0.,0.],[-np.pi]*3,[np.pi]*3,[2.]*3,.05)
path=np.vstack([[1.,0.],np.tile([radius,0.],(20,1))])
angle=math.acos(radius); witness=np.asarray([-angle,2*angle,0.])
reached=geometry(arm.lengths,witness)[0]
assert np.linalg.norm(reached-[radius,0.])<1e-14 and np.all(witness>=arm.lower) and np.all(witness<=arm.upper)
boundary=[]
for method in METHODS:
    policy=escape.Policy('poll',.05,12)
    rows,counts=measured_run(arm,path,method,chosen[method],policy=policy)
    values,q,pos,vel,acc=calculate(arm,path,rows); audit=poll_audit(arm,path,rows,policy)
    accepted=sum(r['accepted'] for r in rows); attempted=sum(r['attempts'] for r in rows)
    assert accepted==0 and attempted==12 and values['nonzero_motion_intervals']==0
    boundary.append({'method':method,'metrics':values,'actual_cost':counts,'accepted':accepted,'attempts':attempted,'audit':audit,
                     'decisions':[r['decision'] for r in rows]})
    raw['boundary_'+method]=np.column_stack([np.arange(len(q))*arm.dt,q,pos,path,np.zeros_like(path)])
save('reachable-no-action-boundary.json',{'radius_m':radius,'feasible_posture_rad':witness.tolist(),'independent_FK_m':reached.tolist(),
    'joint_limits_rad':[arm.lower.tolist(),arm.upper.tolist()],'policy':{'mode':'poll','step_rad':.05,'budget':12},'methods':boundary,
    'conclusion':'All three finite polls exhaust their budgets without moving although the target has an explicit feasible witness. No action is not an unreachability certificate.'})
np.savez_compressed(HERE/'raw-trajectories.npz',**raw)
a,f=groups['near']['adaptive-dls'],groups['near']['fixed-dls']
known=[r for r in paired if r['case']=='known' and r['mode']=='poll']
summary={'legacy_calibration_runs':sum(not r['holdout'] for r in legacy),'legacy_holdout_runs':sum(r['holdout'] for r in legacy),'selected_parameters':chosen,
         'calibration_holdout_path_sets_disjoint':True,'all_methods_share_matched_inputs':True,'legacy_groups':groups,
         'H1':a['rms_m']<=1.1*f['rms_m']+1e-5 and a['peak_rad_s2']<=.7*f['peak_rad_s2']+1e-6,
         'H2':groups['far']['adaptive-dls']['rms_m']<=1.1*groups['far']['pinv']['rms_m']+1e-5,
         'far_adaptive_active_damping_steps':sum(r['active_adaptive_damping_steps'] for r in legacy if r['holdout'] and r['group']=='far' and r['method']=='adaptive-dls'),
         'paired_V3_runs':len(paired),'independent_candidate_FK_checks':sum(r['poll_audit']['independently_checked_candidate_FK'] for r in paired),
         'known_final_error_m':{r['method']:r['final_m'] for r in known},'known_max_later_error_m':{r['method']:r['max_error_m'] for r in known},
         'known_peak_velocity_rad_s':{r['method']:r['peak_velocity'] for r in known},'known_peak_acceleration_rad_s2':{r['method']:r['peak_rad_s2'] for r in known},
         'known_actual_extra_FK':{r['method']:r['actual_cost'].get('extra_fk',0) for r in known},
         'known_actual_SVD':{r['method']:r['actual_cost']['svd'] for r in known},
         'no_action_reachable_counterexample_all_three':True,'boundary_candidate_FK_checks':sum(r['audit']['independently_checked_candidate_FK'] for r in boundary),
         'raw_columns':['t','q1','q2','q3','independent_x','independent_y','target_x','target_y','noise_x','noise_y'],
         'raw_trajectory_sha256':hashlib.sha256((HERE/'raw-trajectories.npz').read_bytes()).hexdigest(),'verdict':'pass'}
save('independent-summary.json',summary)
print(json.dumps(summary,indent=2),flush=True)
