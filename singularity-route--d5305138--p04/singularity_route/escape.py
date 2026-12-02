"""Optional finite null-space poll; all budgets reset at the start of a trace."""
from dataclasses import dataclass
import json
import numpy as np
from .model import fk


@dataclass(frozen=True)
class Policy:
    mode: str = 'poll'
    step_rad: float = .05
    budget: int = 12

    def __post_init__(self):
        if self.mode not in ('observe','poll'):
            raise ValueError("mode must be observe or poll")
        if not np.isfinite(self.step_rad) or self.step_rad <= 0:
            raise ValueError("step_rad must be finite and positive")
        if type(self.budget) is not int or self.budget < 0:
            raise ValueError("budget must be a nonnegative integer")


def decide(policy,remaining,arm,q,start,target,base_vel,s,Vt):
    dt=arm.dt
    scale=sum(arm.lengths)
    distance=float(np.linalg.norm(start-target))
    stationary=bool(distance>1e-6*scale and np.max(np.abs(dt*base_vel))<=1e-10)
    event=dict(stationary=int(stationary),decision='moving_or_at_target',attempts=0,skips=0,
               probe_fk=0,comparison_fk=0,extra_svd=0,rejected=0,accepted=0,
               budget_left=remaining,direction=0,current_distance=distance,
               baseline_distance=None,chosen_distance=None,candidates_json="[]")
    if not stationary:
        return base_vel,event
    if policy.mode=='observe' or not remaining:
        event['decision']='observed' if policy.mode=='observe' else 'budget_exhausted'
        return base_vel,event
    basis=Vt[s>1e-10*s[0]]
    projector=np.eye(3)-basis.T@basis
    nominal=np.clip(q+dt*base_vel,arm.lower,arm.upper)
    baseline=float(np.linalg.norm(fk(arm.lengths,nominal)-target))
    event.update(comparison_fk=1,baseline_distance=baseline,chosen_distance=baseline)
    best=min(distance,baseline)-1e-12*scale
    chosen=base_vel
    trials=[]
    for i in range(min(6,remaining)):
        axis=i//2
        sign=1 if i%2==0 else -1
        d=sign*projector[:,axis]
        trial=dict(direction=sign*(axis+1))
        trials.append(trial)
        event['attempts']+=1
        norm=np.max(np.abs(d))
        if norm<=1e-12:
            trial['status']='zero_direction'
            event['skips']+=1
            continue
        step=np.clip(policy.step_rad*d/norm,
                     np.maximum(-arm.speed*dt,arm.lower-q),np.minimum(arm.speed*dt,arm.upper-q))
        if not np.any(step):
            trial['status']='blocked'
            event['skips']+=1
            continue
        after=np.clip(q+step,arm.lower,arm.upper)
        error=float(np.linalg.norm(fk(arm.lengths,after)-target))
        trial.update(status='evaluated',step=step.tolist(),distance=error)
        event['probe_fk']+=1
        if error<best:
            best=error
            chosen=(after-q)/dt
            event.update(direction=sign*(axis+1),chosen_distance=error,accepted=1)
    event['candidates_json']=json.dumps(trials,separators=(',',':'))
    event['budget_left']-=event['attempts']
    event['rejected']=event['probe_fk']-event['accepted']
    event['decision']='accepted' if event['accepted'] else 'no_descent'
    return chosen,event
