"""Endpoint-controlled propagation and separately implemented reference."""
import numpy as np
from scipy.stats import binom, beta, norm
from .model import draw, analyze

def probability_band(k,n,alpha):
    return [float(beta.ppf(alpha/2,k,n-k+1)) if k else 0.,
            float(beta.ppf(1-alpha/2,k+1,n-k)) if k<n else 1.]

def endpoint_band(x,p,tail):
    n = len(x)
    lo = int(binom.ppf(tail,n,p))-1
    hi = int(binom.ppf(1-tail,n,p))
    return [float(x[lo]) if lo>=0 else None,float(x[hi]) if hi<n else None]

def simulate(c,seed,looks,tolerance):
    rng = np.random.default_rng(seed)
    result = analyze(c)
    chunks,inputs,history = [],[],[]
    previous = 0
    for n in looks:
        y,raw = draw(c,rng,n-previous)
        previous = n
        chunks.append(y)
        inputs.append(raw)
        x = np.sort(np.concatenate(chunks))
        q = np.quantile(x,[.025,.975])
        bands = [endpoint_band(x,p,.05/(4*len(looks))) for p in (.025,.975)]
        converged = all(None not in b and b[1]-b[0]<=tolerance*(q[1]-q[0]) for b in bands)
        history.append(dict(calls=n,valid=len(x),quantiles=q.tolist(),bands=bands,converged=bool(converged)))
        if converged:
            break
    result.update(mc_calls=n,stopped_by="tolerance" if converged else "cap",
                  invalid_probability=(n-len(x))/n,invalid_band=probability_band(n-len(x),n,.05/len(looks)),
                  empirical_input_covariance=np.cov(np.concatenate(inputs).T).tolist(),history=history)
    intervals = {"mc":q.tolist()}
    for method,key in [("gum","gum_u_ohm"),("diagonal","diagonal_u_ohm")]:
        w = norm.ppf(.975)*result[key]
        intervals[method]=[result["nominal_ohm"]-w,result["nominal_ohm"]+w]
    result.update(intervals_ohm=intervals)
    return result,x

def independent_check(c,seed,n,intervals,alpha,variance_exists):
    rng = np.random.Generator(np.random.Philox(seed))
    u = rng.random((n,4))
    for j,(a,law) in enumerate(zip(c.widths,c.laws)):
        t = u[:,j]
        if law == "uniform":
            u[:,j] = a*(2*t-1)
        else:
            u[:,j] = a*np.where(t<.5,np.sqrt(2*t)-1,1-np.sqrt(2*(1-t)))
    supply = c.vin + u[:,1]+u[:,2]
    output = c.vout + u[:,1]+u[:,3]
    ok = supply>output
    r = (c.rref+u[ok,0])/(supply[ok]/output[ok]-1)
    if not any(c.widths):
        r.fill(c.rref*c.vout/(c.vin-c.vout))
    checks = {}
    for method,(lo,hi) in intervals.items():
        count = int(np.count_nonzero((lo<=r)&(r<=hi)))
        checks[method] = dict(count=count,mass=count/len(r),band=probability_band(count,len(r),alpha))
    return dict(calls=n,valid=len(r),invalid_probability=1-len(r)/n,
                quantiles_ohm=np.quantile(r,[.025,.975]).tolist(),
                sd_ohm=float(np.std(r,ddof=1)) if variance_exists else None,methods=checks)
