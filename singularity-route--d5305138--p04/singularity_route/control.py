from dataclasses import dataclass
import numpy as np
from .model import fk, jacobian
from .escape import decide

METHODS = ('pinv', 'fixed-dls', 'adaptive-dls')

@dataclass
class Arm:
    lengths: list
    q0: list
    lower: list
    upper: list
    speed: list
    dt: float

    def __post_init__(self):
        for key in ('lengths','q0','lower','upper','speed'):
            a = np.asarray(getattr(self,key), dtype=np.float64)
            if a.shape != (3,) or not np.isfinite(a).all():
                raise ValueError(f'{key} requires three finite numbers')
            setattr(self,key,a)
        if np.any(self.lengths<=0) or np.any(self.speed<=0):
            raise ValueError('lengths and speed must be positive')
        if np.any(self.lower>=self.upper) or np.any(self.q0<self.lower) or np.any(self.q0>self.upper):
            raise ValueError('q0 must lie inside valid joint intervals')
        if not np.isfinite(self.dt) or self.dt<=0:
            raise ValueError('dt must be finite and positive')


def track(arm,path,method,amplitude=.075,threshold=.14,noise=None,policy=None):
    path=np.asarray(path,dtype=np.float64)
    if path.ndim!=2 or path.shape[1]!=2 or len(path)<2 or not np.isfinite(path).all():
        raise ValueError('path needs at least two finite x,y pairs')
    if method not in METHODS or not np.isfinite([amplitude,threshold]).all() or amplitude<0 or threshold<=0:
        raise ValueError('unknown method or invalid damping')
    noise=np.zeros_like(path) if noise is None else np.asarray(noise,dtype=np.float64)
    if noise.shape!=path.shape or not np.isfinite(noise).all():
        raise ValueError('noise must match path shape and be finite')
    dt=arm.dt
    q=arm.q0.copy()
    prev=np.zeros(3)
    rows=[]
    remaining=policy.budget if policy is not None else 0
    for i,delta in enumerate(np.diff(path,axis=0)):
        start=fk(arm.lengths,q)
        J=jacobian(arm.lengths,q)
        U,s,Vt=np.linalg.svd(J,full_matrices=False)
        lam=0. if method=='pinv' else amplitude
        if method=='adaptive-dls':
            lam*=max(0.,1.-(s[-1]/threshold)**2)
        gains=(s/(s*s+lam*lam) if lam else
               np.divide(1.,s,out=np.zeros_like(s),where=s>1e-10*s[0]))
        request=delta/dt+5*(path[i]-start-noise[i])
        cmd=Vt.T@(gains*(U.T@request))
        vel=np.clip(cmd,np.maximum(-arm.speed,(arm.lower-q)/dt),
                    np.minimum(arm.speed,(arm.upper-q)/dt))
        baseline_vel=vel
        if policy is not None:
            vel,event=decide(policy,remaining,arm,q,start,path[i+1]-noise[i],vel,s,Vt)
            remaining=event["budget_left"]
        q=np.clip(q+dt*vel,arm.lower,arm.upper)
        end=fk(arm.lengths,q)
        pred=J@vel
        actual_residual=np.linalg.norm((end-start)/dt-request)
        row=dict(actual_residual_mps=actual_residual,t=(i+1)*dt,target_x=path[i+1,0],target_y=path[i+1,1],x=end[0],y=end[1],
                 sigma_max=s[0],sigma_min=s[-1],damping=lam,saturated=int(np.any(abs(cmd-baseline_vel)>1e-10)),
                 error_m=np.linalg.norm(end-path[i+1]),linear_residual_mps=np.linalg.norm(pred-request),
                 integration_residual_m=np.linalg.norm(end-start-dt*pred),distance_m=np.linalg.norm(end-start),
                 reference_distance_m=np.linalg.norm(delta))
        for prefix,values in [('q',q),('cmd',cmd),('vel',vel),('acc',(vel-prev)/dt)]:
            row.update({f'{prefix}{j}':v for j,v in enumerate(values,1)})
        if policy is not None:
            row.update(event)
            row.update({f"base_vel{j}":v for j,v in enumerate(baseline_vel,1)})
        rows.append(row)
        prev=vel
    return rows


def metrics(rows):
    length=sum(r['reference_distance_m'] for r in rows)
    return dict(rms_m=float(np.sqrt(np.mean([r['error_m']**2 for r in rows]))),
                peak_rad_s2=max(abs(r[f'acc{j}']) for r in rows for j in (1,2,3)),
                travel_ratio=sum(r['distance_m'] for r in rows)/length if length else None,
                saturated_fraction=np.mean([r['saturated'] for r in rows]))
