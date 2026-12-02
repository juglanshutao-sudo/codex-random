"""Design and estimate a normalized two-mode thermal decay (times in seconds)."""
import numpy as np
from scipy.optimize import least_squares

LOW, HIGH = .25, 24.
START, END = .05, 20.


def signal(t, fast, slow, weight):
    return weight*np.exp(-t/fast) + (1.-weight)*np.exp(-t/slow)


def jacobian(t, fast, slow, weight):
    """Columns are derivatives wrt log(fast), log(slow), and weight."""
    a, b = np.exp(-t/fast), np.exp(-t/slow)
    return np.column_stack((weight*t/fast*a, (1-weight)*t/slow*b, a-b))


def criteria(info):
    # Singular three-parameter models have unbounded local uncertainty.
    eigenvalues = np.linalg.eigvalsh(info)
    good = eigenvalues[...,0] > 1e-12*eigenvalues[...,-1]
    variance = np.full(good.shape, np.inf)
    if np.any(good):
        inverse = np.linalg.inv(info[good])
        variance[good] = np.maximum(inverse[...,0,0], inverse[...,1,1])
    return variance.max(axis=-1)


def objective(times, scenarios):
    jac = np.stack([jacobian(times,*p) for p in scenarios])
    return float(criteria(jac.transpose(0,2,1) @ jac))


def schedules(n, scenarios):
    if not 5 <= n <= 64 or not scenarios:
        raise ValueError('budget must be 5–64 and the design envelope must contain scenarios')
    for f, s, w in scenarios:
        if not LOW < f < s < HIGH or not 0 < w < 1:
            raise ValueError('design envelope needs distinct interior times and positive component weights')
    linear, log = np.linspace(START,END,n), np.geomspace(START,END,n)
    candidates = np.unique(np.concatenate((np.geomspace(START, END, 70), linear, log)))
    # Treat time slots as distinct only if separated by >= 0.5 ms.
    J = np.stack([jacobian(candidates,*p) for p in scenarios], axis=1)
    contributions = np.einsum('tpi,tpj->tpij',J,J)
    def exchange(start):
        ids = np.searchsorted(candidates,start)
        score = objective(candidates[ids],scenarios)
        for _ in range(10):
            initial = score
            for i in range(n):
                other = np.delete(ids,i)
                rest = contributions[other].sum(axis=0)
                scores = criteria(rest[None,:,:,:]+contributions)
                scores[np.min(abs(candidates[:,None]-candidates[other]),axis=1)<.0005] = np.inf
                j = int(np.argmin(scores))
                if scores[j] < score*(1.-1e-10):
                    ids[i], score = j, scores[j]
            if score >= initial*(1.-1e-9): break
        return score, np.sort(candidates[ids])
    choices = [exchange(start) for start in (linear,log)]
    return {'uniform':linear,'log':log,'fisher':min(choices,key=lambda q:q[0])[1]}


class Profile:
    """Globally scan ordered tau pairs with exact conditional LS for w, then locally refine."""
    def __init__(self, t, grid_size=58):
        self.t = np.asarray(t,float)
        if self.t.ndim!=1 or len(self.t)<3 or not np.all(np.isfinite(self.t)) or np.min(self.t)<0:
            raise ValueError('need at least three finite, nonnegative times')
        tau = np.geomspace(LOW,HIGH,grid_size)
        i,j = np.triu_indices(grid_size)
        self.fast,self.slow = tau[i],tau[j]
        self.base = np.exp(-self.t[None,:]/self.slow[:,None])
        self.delta = np.exp(-self.t[None,:]/self.fast[:,None])-self.base
        self.norm = (self.delta**2).sum(axis=1)

    def estimate(self, y, sigma):
        y = np.asarray(y,float)
        if y.shape!=self.t.shape or not np.all(np.isfinite(y)) or not np.isfinite(sigma) or sigma<=0:
            raise ValueError('values must match times and sigma must be positive')
        residual = y[None,:] - self.base
        weights = np.divide((residual*self.delta).sum(axis=1),self.norm,
                            out=np.full_like(self.norm,.5),where=self.norm>0).clip(0,1)
        rss = ((residual-weights[:,None]*self.delta)**2).sum(axis=1)
        first = int(np.argmin(rss))
        apart = np.maximum(abs(np.log(self.fast/self.fast[first])),abs(np.log(self.slow/self.slow[first])))>.42
        second = int(np.argmin(np.where(apart,rss,np.inf)))
        params = np.array([self.fast[first],self.slow[first],weights[first]])
        best = rss[first]
        def fun(p):return signal(self.t,np.exp(p[0]),np.exp(p[1]),p[2])-y
        def deriv(p):return jacobian(self.t,np.exp(p[0]),np.exp(p[1]),p[2])
        for k in (first,second):
            p = [np.log(self.fast[k]),np.log(self.slow[k]),weights[k]]
            fit = least_squares(fun,p,jac=deriv,bounds=([np.log(LOW),np.log(LOW),0.],[np.log(HIGH),np.log(HIGH),1.]),gtol=1e-12,ftol=1e-12,xtol=1e-12,max_nfev=110)
            new = fit.fun @ fit.fun
            if new < best:
                fast,slow = np.exp(fit.x[:2]); w = fit.x[2]
                if fast>slow: fast,slow,w=slow,fast,1.-w
                params = np.array([fast,slow,w]); best = new
        # Projection of the two-parameter 95% likelihood-ratio contour (known sigma).
        inside = rss <= best + 5.991464547*sigma*sigma
        f,s,w = params
        return dict(fast=float(f),slow=float(s),weight=float(w),rss=float(best),
                    fast_lo=float(min([f,*self.fast[inside]])), fast_hi=float(max([f,*self.fast[inside]])),
                    slow_lo=float(min([s,*self.slow[inside]])), slow_hi=float(max([s,*self.slow[inside]])))


def profiled_rss(t,y,f,s):
    base = np.exp(-t/s); delta = np.exp(-t/f)-base
    w = np.clip(delta@(y-base)/(delta@delta),0,1) if np.any(delta) else .5
    return float(np.sum((y-base-w*delta)**2))
