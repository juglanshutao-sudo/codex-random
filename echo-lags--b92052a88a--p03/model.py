"""Stationary two-delay data generator, lag estimator and inference."""
from dataclasses import asdict, dataclass, replace
from math import ceil, isfinite, sqrt

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.signal import lfilter
from scipy.stats import beta


METHODS = ('raw', 'oracle', 'fitted')


@dataclass(frozen=True)
class Condition:
    name: str = "persistent"
    n: int = 384
    rho: float = 0.90
    lag1: int = 4
    lag2: int = 6
    b1: float = 1.0
    b2: float = 0.55
    noise: float = 0.5
    max_lag: int = 12
    seed: int = 301
    trials: int = 240
    calibration: int = 399
    audit: int = 240

    def check(self):
        if not isinstance(self.name,str) or not self.name.strip():
            raise ValueError('name must be a nonempty string')
        bounds = {'n':(24,100_000), 'max_lag':(1,256), 'lag1':(0,256),
                  'lag2':(0,256), 'seed':(0,2**32-1), 'trials':(2,10000),
                  'calibration':(19,10000),'audit':(2,10000)}
        for key,(low,high) in bounds.items():
            value = getattr(self,key)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f'{key} must be an integer from {low} to {high}')
        for key in ('rho','b1','b2','noise'):
            value = getattr(self,key)
            if type(value) not in (float,int) or not isfinite(value):
                raise ValueError(f'{key} must be a finite number')
        if not 0 <= self.lag1 < self.lag2 <= self.max_lag <= self.n - 9:
            raise ValueError('require 0 <= lag1 < lag2 <= max_lag <= n-9')
        if abs(self.rho) >= 1 or min(abs(self.b1),abs(self.b2)) == 0 or self.noise < 0:
            raise ValueError('require |rho| < 1, two nonzero amplitudes and noise >= 0')
        if max(abs(self.b1),abs(self.b2),self.noise)>1e6:
            raise ValueError('amplitudes and noise must be within ±1,000,000')
        return self


def generate(c, rng, null=False):
    # Starting at the stationary marginal removes the need for a burn-in.
    u = rng.normal(scale=sqrt(1-c.rho*c.rho),size=c.n+c.lag2)
    u[0] = rng.normal()
    history = lfilter([1.], [1.,-c.rho], u)
    x = history[c.lag2:]
    disturbance = rng.normal(size=c.n)
    if null:
        return x, disturbance
    first = c.lag2-c.lag1
    y = c.b1*history[first:first+c.n] + c.b2*history[:c.n] + c.noise*disturbance
    return x,y


def center_scale(v):
    if not np.all(np.isfinite(v)):
        raise ValueError('series contains a missing or nonfinite number')
    scale = np.max(np.abs(v))
    if scale == 0:
        raise ValueError('a constant series has undefined correlation')
    z = v/scale
    return z-z.mean()


def fit_rho(x):
    left = x[:-1] - x[:-1].mean()
    right = x[1:] - x[1:].mean()
    norm = left @ left
    if norm == 0:
        raise ValueError('input is constant in the AR fit window')
    return float((left @ right)/norm)


def lag_scan(x,y,a,L):
    u = x[1:] - a*x[:-1]
    v = y[1:] - a*y[:-1]
    columns = sliding_window_view(u,L+1)[:,::-1]
    cols = columns - columns.mean(axis=0)
    target = v[L:] - v[L:].mean()
    norms = np.sqrt(np.einsum('ij,ij->j',cols,cols) * (target @ target))
    if not np.all(norms > 0):
        raise ValueError('a filtered series is constant on the aligned lag window')
    return np.clip(np.einsum('ij,i->j',cols,target)/norms,-1,1)


def estimate(x,y,L,oracle=None):
    x,y = center_scale(x),center_scale(y)
    fitted = fit_rho(x)
    filters = {'raw':0.,'fitted':fitted}
    if oracle is not None:
        filters['oracle'] = oracle
    return fitted,{m:lag_scan(x,y,a,L) for m,a in filters.items()}


def population(c,a):
    def gamma(k):
        r = c.rho
        return (1+a*a)*r**abs(k) - a*(r**abs(k-1)+r**abs(k+1))
    if a == c.rho:
        # Exact whitened covariance avoids cancellation outside the taps.
        def gamma(k):
            return 1-a*a if k == 0 else 0.
    vx = gamma(0)
    vy = (c.b1**2+c.b2**2)*vx+2*c.b1*c.b2*gamma(c.lag2-c.lag1)+c.noise**2*(1+a*a)
    return np.array([(c.b1*gamma(k-c.lag1)+c.b2*gamma(k-c.lag2))/sqrt(vx*vy)
                     for k in range(c.max_lag+1)])


def peaks(profile):
    return np.argsort(-np.abs(profile),kind='stable')[:2]


def interval(hits,total):
    z = 1.959963984540054
    p = hits/total
    mid = (p+z*z/(2*total))/(1+z*z/total)
    half = z*sqrt(p*(1-p)/total+z*z/(4*total**2))/(1+z*z/total)
    return [max(0.,mid-half),min(1.,mid+half)]


def paired(success,baseline):
    gains = int(np.count_nonzero(success & ~baseline))
    losses = int(np.count_nonzero(baseline & ~success))
    n = len(success)

    def exact(count):
        return (0 if count == 0 else beta.ppf(.0125,count,n-count+1),
                1 if count == n else beta.ppf(.9875,count+1,n-count))

    lo1,hi1 = exact(gains)
    lo2,hi2 = exact(losses)
    return {'gain_only':gains,'loss_only':losses,'delta':(gains-losses)/n,
            'ci95':[float(lo1-hi2),float(hi1-lo2)]}


def study(c):
    streams = np.random.SeedSequence(c.seed).spawn(3)
    rows, profiles = [], []
    truth = {c.lag1,c.lag2}
    thresholds, successes, detections, audits = {}, {}, {}, {}
    for part,reps,stream in zip(('calibration','signal','null_audit'),
                                (c.calibration,c.trials,c.audit),streams):
        rng = np.random.default_rng(stream)
        partition = {m:[] for m in METHODS}
        for trial in range(reps):
            x,y = generate(c,rng,null=part != 'signal')
            fitted,curves = estimate(x,y,c.max_lag,c.rho)
            for method in METHODS:
                curve = curves[method]
                top = peaks(curve)
                exact_hit = int(set(top)==truth) if part=='signal' else ''
                maximum = float(abs(curve[top[0]]))
                passes = int(maximum>thresholds[method]) if method in thresholds else ''
                detected = (int(exact_hit and abs(curve[top[1]])>thresholds[method])
                            if part=='signal' else '')
                row = (c.name,part,trial,method,fitted,int(top[0]),int(top[1]),
                       float(curve[top[0]]),float(curve[top[1]]),exact_hit,passes,detected)
                rows.append(row)
                partition[method].append((maximum,exact_hit,passes,detected))
                if trial == 0 and part=='signal':
                    profiles.append((method,curve.copy()))
        if part=='calibration':
            rank = ceil(.95*(reps+1))
            thresholds = {m:sorted(a[0] for a in vals)[rank-1] for m,vals in partition.items()}
        elif part=='signal':
            successes = {m:np.array([bool(a[1]) for a in vals]) for m,vals in partition.items()}
            detections = {m:sum(a[3] for a in vals) for m,vals in partition.items()}
        else:
            audits = {m:sum(a[2] for a in vals) for m,vals in partition.items()}
    results = {}
    for m,hits in successes.items():
        count = int(hits.sum())
        results[m] = {'hits':count,'recovery':count/c.trials,'ci95':interval(count,c.trials),
                      'threshold':thresholds[m],'detected':detections[m],
                      'false_alarms':audits[m],'fwer':audits[m]/c.audit,
                      'fwer_ci95':interval(audits[m],c.audit)}
        if m!='raw':
            results[m]['paired_vs_raw'] = paired(hits,successes['raw'])
    return {'condition':asdict(c),'results':results},rows,profiles


def defaults():
    c = Condition()
    return [c,replace(c,name='white input',rho=0.,seed=302),
            replace(c,name='short + noisy',n=96,noise=2.,seed=303),
            replace(c,name='opposite sign',b2=-.55,seed=304),
            replace(c,name='adjacent',lag2=5,seed=305)]
