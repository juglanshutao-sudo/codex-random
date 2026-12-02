import time
import numpy as np
from .core import Tracker


def scenario(d, r, seed, steps):
    model = dict(x=[0,.4,0], F=[[1,.2,0],[0,1,0],[0,0,1]],
                 G=[[.0004,0],[.004,0],[0,.0001]], H=[[1,0,1],[1,d,1-d]],
                 L=[[1,0,0],[.2,.5,0],[-.1,.1,.3]], V=[[r,0],[.3*r,r]])
    a = {k:np.array(v) for k,v in model.items()}
    rng = np.random.default_rng(seed)
    x = a['x']+a['L']@rng.standard_normal(3)
    truth,observations = [],[]
    for _ in range(steps):
        x = a['F']@x+a['G']@rng.standard_normal(2)
        truth.append(x)
        observations.append(a['H']@x+a['V']@rng.standard_normal(2))
    return model,np.array(observations),np.array(truth)


def run_case(model, z, ref, method, dtype, scale, truth=None):
    scale = np.asarray(scale,float)
    tracker = Tracker(model,method,dtype,scale)
    rows = []
    cost = 0
    failure = None
    for t, sample in enumerate(z):
        try:
            start = time.process_time_ns()
            try:
                with np.errstate(over='raise',invalid='raise',divide='raise'):
                    x,P,K,v = tracker.step(sample)
            finally:
                cost += time.process_time_ns()-start
            if not all(arr.dtype == np.dtype(dtype) for arr in (x,P,K,v,tracker.C)):
                raise RuntimeError("unexpected filter dtype")
            x,P,K = x/scale,P/scale[:,None]/scale,K/scale[:,None]
            if not all(np.isfinite(arr).all() for arr in (x,P,K,v)):
                raise FloatingPointError('nonfinite output')
            ev = np.linalg.eigvalsh((P+P.T)/2)
            if ev[0] < -64*np.finfo(dtype).eps*max(1e-30,max(abs(ev))):
                raise FloatingPointError('negative physical posterior eigenvalue')
        except (np.linalg.LinAlgError,FloatingPointError,ValueError) as exc:
            failure = dict(step=t+1,reason=str(exc))
            break
        errors = {name:float(np.linalg.norm(val-target)/max(np.linalg.norm(target),1e-30))
                  for name,val,target in zip(('state','cov','gain'),(x,P,K),ref[t])}
        rows.append(dict(step=t+1,x=x.tolist(),P=P.tolist(),K=K.tolist(),innovation=v.tolist(),
                         min_eig=float(ev[0]),**errors,
                         latent_distance=None if truth is None else float(np.linalg.norm(x-truth[t]))))
    return rows, dict(accepted=len(rows),failure=failure,cpu_ns=cost,dtype=dtype,
                      qr_per_success=2 if method=='qr' else 0,
                      triangular_solves_per_success=1 if method=='qr' else 2)
