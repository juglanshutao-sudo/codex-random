"""Independent geometric audit with a complete finite pose-data boundary.

No inverse-kinematics implementation is imported. Invalid input is never certified
partially: all checks fail and the schema errors describe the offending field.
"""
from __future__ import annotations
import math
from .score import interpolate, active_contacts, validate, number, vector, ScoreError

CHECK_NAMES=("complete_pose_structure","fixed_bone_lengths","joint_angle_limits","rig_attachment",
             "source_targets_consistent","honest_residuals","reported_angles_consistent","contact_lock","frame_continuity")


def _integer(v,label):
    number(v,label)
    if not isinstance(v,int) or isinstance(v,bool) or v<0:
        raise ScoreError(f"{label}: expected a nonnegative integer")


def _finite_tree(value,label):
    if isinstance(value,float) and not math.isfinite(value):
        raise ScoreError(f"{label}: non-finite number")
    if isinstance(value,dict):
        for k,v in value.items():_finite_tree(v,f"{label}.{k}")
    elif isinstance(value,list):
        for k,v in enumerate(value):_finite_tree(v,f"{label}[{k}]")


def validate_pose_records(score,frames):
    """Raise ScoreError before numeric work on malformed or non-finite poses."""
    validate(score)
    if not isinstance(frames,list) or not frames:raise ScoreError("poses: expected a nonempty list")
    previous=None
    for i,f in enumerate(frames):
        label=f"poses[{i}]"
        _finite_tree(f,label)
        if not isinstance(f,dict):raise ScoreError(f"{label}: expected an object")
        try:
            _integer(f['frame'],label+'.frame')
            t=number(f['time'],label+'.time')
            if not 0<=t<=score['duration']:raise ScoreError(f"{label}.time: outside score")
            if previous and (t<=previous['time'] or f['frame']<=previous['frame']):raise ScoreError(f"{label}: non-increasing frame/time")
            for key in ('root','root_requested'):vector(f[key],label+'.'+key)
            number(f['rotation'],label+'.rotation')
            if f['contact_priority'] not in ('pins-first','root-first'):raise ScoreError(f"{label}.contact_priority: invalid policy")
            cr=f['contact']
            if not isinstance(cr,dict):raise ScoreError(f"{label}.contact: expected an object")
            for key in ('max_residual','root_correction'):
                if number(cr[key],label+'.contact.'+key)<0:raise ScoreError(f"{label}.contact.{key}: negative value")
            if cr['status'] not in ('free','locked','root_priority','contact_conflict','pin_slip_root_priority'):raise ScoreError(f"{label}.contact.status: unknown status")
            if 'optimizer_success' in cr and not isinstance(cr['optimizer_success'],bool):raise ScoreError(f"{label}.contact.optimizer_success: expected boolean")
            if not isinstance(f['chains'],dict) or set(f['chains'])!=set(score['rig']['chains']):raise ScoreError(f"{label}.chains: differs from recipe")
            for name,c in f['chains'].items():
                prefix=f'{label}.chains.{name}';n=len(score['rig']['chains'][name]['lengths'])
                if not isinstance(c,dict):raise ScoreError(f"{prefix}: expected an object")
                if not isinstance(c['points'],list) or len(c['points'])!=n+1:raise ScoreError(f"{prefix}.points: expected {n+1} joints")
                for j,p in enumerate(c['points']):vector(p,f'{prefix}.points[{j}]')
                vector(c['angles'],prefix+'.angles',n)
                for key in ('target','authored_target','length_reach'):vector(c[key],prefix+'.'+key)
                if c['length_reach'][0]<0 or c['length_reach'][1]<c['length_reach'][0]:raise ScoreError(f"{prefix}.length_reach: invalid interval")
                for key in ('residual','authored_residual','distance'):
                    if number(c[key],prefix+'.'+key)<0:raise ScoreError(f"{prefix}.{key}: negative value")
                _integer(c['iterations'],prefix+'.iterations')
                if not isinstance(c['locked'],bool):raise ScoreError(f"{prefix}.locked: expected boolean")
                if c['status'] not in ('reached','outside_length_reach','constrained_or_unresolved'):raise ScoreError(f"{prefix}.status: invalid status")
            previous=f
        except (KeyError,TypeError,IndexError) as e:raise ScoreError(f"{label}: missing/invalid field {e}") from e
    return frames


def _invalid(frames,errors):
    return {'frame_count':len(frames) if isinstance(frames,list) else 0,'chain_samples':0,
            'checks':{name:False for name in CHECK_NAMES},'passed':False,'structure_errors':errors,
            'interpretation':'Input rejected before certification; geometric metrics are unavailable.'}


def _finite(v,label):
    if not math.isfinite(v):raise ScoreError(f"{label}: derived non-finite value/overflow")
    return v


def audit(score,frames,*,step_limit=.18,contact_tolerance=2e-4):
    try:
        if number(step_limit,'step_limit')<=0 or number(contact_tolerance,'contact_tolerance')<=0:raise ScoreError('Audit tolerances must be positive')
        validate_pose_records(score,frames)
    except (ScoreError,TypeError,ValueError,OverflowError) as e:return _invalid(frames,[str(e)])
    lengths=angles=contacts=reports=steps=targets=anchors=reported_angles=correction=0.0
    worst=None;unresolved=total=0;previous=None;errors=[]
    try:
        for i,f in enumerate(frames):
            locks=active_contacts(score,f['time']);pin_errors=[]
            expected_rotation=interpolate(score['tracks']['rotation'],f['time'])
            targets=max(targets,_finite(abs(expected_rotation-f['rotation']),'rotation difference'))
            if f['contact_priority']!=score.get('contact_priority','pins-first'):errors.append(f'frame {i}: contact policy differs from recipe')
            for name,c in f['chains'].items():
                rig=score['rig']['chains'][name];ps=c['points'];prev_angle=f['rotation']
                for j,(a,b) in enumerate(zip(ps,ps[1:])):
                    measured_length=_finite(math.dist(a,b),'bone distance')
                    lengths=max(lengths,abs(measured_length-rig['lengths'][j]))
                    absolute=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]));relative=absolute-prev_angle
                    lo,hi=rig['limits'][j]
                    angles=max(angles,min(max(lo-v,0,v-hi) for v in (relative+360*k for k in range(-4,5))))
                    reported_angles=max(reported_angles,abs((c['angles'][j]-relative+180)%360-180),max(lo-c['angles'][j],0,c['angles'][j]-hi))
                    prev_angle=absolute
                authored=interpolate(score['tracks']['targets'][name],f['time']);target=locks[name]['point'] if name in locks else authored
                targets=max(targets,_finite(math.dist(c['target'],target),'target distance'),_finite(math.dist(c['authored_target'],authored),'authored target distance'))
                if c['locked']!=(name in locks):errors.append(f'frame {i} {name}: locked flag differs from source')
                measured=_finite(math.dist(ps[-1],target),'endpoint residual')
                total_length=sum(rig['lengths']);reach=[max(0,2*max(rig['lengths'])-total_length),total_length]
                reports=max(reports,abs(measured-c['residual']),abs(_finite(math.dist(ps[-1],authored),'authored residual')-c['authored_residual']),
                            abs(_finite(math.dist(ps[0],target),'target distance')-c['distance']),math.dist(reach,c['length_reach']))
                if name in locks:contacts=max(contacts,measured);pin_errors.append(measured)
                if measured>2e-4:unresolved+=1
                total+=1
                a=math.radians(f['rotation']);x,y=rig['anchor']
                origin=[f['root'][0]+math.cos(a)*x-math.sin(a)*y,f['root'][1]+math.sin(a)*x+math.cos(a)*y]
                anchors=max(anchors,_finite(math.dist(ps[0],origin),'anchor distance'))
                if previous:
                    for j,(a,b) in enumerate(zip(previous['chains'][name]['points'],ps)):
                        delta=_finite(math.dist(a,b),'joint step')
                        if delta>steps:steps=delta;worst={'time':f['time'],'chain':name,'joint':j}
            requested=interpolate(score['tracks']['root'],f['time'])
            targets=max(targets,_finite(math.dist(requested,f['root_requested']),'requested root'))
            rc=_finite(math.dist(f['root'],requested),'root correction');correction=max(correction,rc)
            reports=max(reports,abs(rc-f['contact']['root_correction']),abs(max(pin_errors,default=0)-f['contact']['max_residual']))
            for v in (lengths,angles,contacts,reports,steps,targets,anchors,reported_angles,correction):_finite(v,'aggregated metric')
            previous=f
    except (ValueError,OverflowError,ScoreError) as e:return _invalid(frames,[str(e)])
    checks=dict(zip(CHECK_NAMES,[not errors,lengths<=1e-8,angles<=1e-6,anchors<=1e-8,targets<=1e-9,reports<=1e-9,reported_angles<=1e-6,contacts<=contact_tolerance,steps<=step_limit]))
    return {'frame_count':len(frames),'chain_samples':total,'checks':checks,'passed':all(checks.values()),
      'max_bone_length_error':lengths,'max_angle_violation_degrees':angles,'max_anchor_error':anchors,'max_source_target_error':targets,
      'max_contact_error':contacts,'max_residual_report_error':reports,'max_reported_angle_error_degrees':reported_angles,
      'max_joint_step':steps,'step_threshold':step_limit,'worst_joint_step':worst,'max_root_correction':correction,
      'unresolved_chain_samples':unresolved,'structure_errors':errors,
      'interpretation':'Finite complete data only. Geometry is recomputed from points and source contacts. Unresolved targets remain explicit; sampled continuity is not a general proof.'}
