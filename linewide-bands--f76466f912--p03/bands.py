"""Continuous-domain coverage of two simple linear regression confidence bands."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
import math

import numpy as np

from calibration import arc_width, calibrated, constants, coverage


@dataclass
class Design:
    x: np.ndarray
    anchor: float
    center_offset: float
    scale: float
    z: np.ndarray

    @classmethod
    def build(cls, values):
        x = np.asarray(values, dtype=float)
        if x.ndim != 1 or x.size < 3 or not np.isfinite(x).all():
            raise ValueError("design requires at least three finite numbers")
        # All fits and queries share one local frame. The mean itself can fall
        # between adjacent representable values of the original coordinate.
        anchor = float(x[0])
        with np.errstate(over="ignore", invalid="ignore"):
            offsets = x-anchor
            span = np.max(np.abs(offsets))
            if not 0 < span < np.inf:
                raise ValueError("design spread must be positive and representable")
            center_offset = float(np.mean(offsets/span)*span)
            centered = offsets-center_offset
            scale = float(span*np.sqrt(np.mean((centered/span)**2)))
        if not 0 < scale < np.inf:
            raise ValueError("design scale must be positive and representable")
        return cls(x, anchor, center_offset, scale, centered/scale)

    @property
    def center(self):
        """Nearest floating-point display value; fit calculations use local offsets."""
        return self.anchor+self.center_offset

    def offset(self, x):
        if x is None:
            return self.center_offset
        if isinstance(x, str):
            try:
                with localcontext() as ctx:
                    ctx.prec = 1100
                    delta = float(Decimal(x)-Decimal.from_float(self.anchor))
            except (InvalidOperation,OverflowError):
                raise ValueError("query coordinate must be a finite number") from None
        else:
            delta = float(x)-self.anchor
        if not math.isfinite(delta):
            raise ValueError("query offset must be finite")
        return delta

    def standardize(self, x):
        z = (self.offset(x)-self.center_offset)/self.scale
        if not math.isfinite(z):
            raise ValueError("standardized coordinate exceeds floating-point range")
        return z


def values_for(n, layout):
    if not 3 <= n <= 100000:
        raise ValueError("sample size must be between 3 and 100000")
    x = np.linspace(-1, 1, n)
    if layout == "leverage":
        x[-1] = 5
    return x


def critical(n, level):
    point, whole = constants(n-2,level)
    return {"t":point, "WH":whole}


def projection(a, b, z):
    if np.isinf(z):
        return np.abs(b)
    length = np.hypot(1,z)
    return np.abs(a/length+b*(z/length))


def interval_score(a, b, lo, hi):
    arc_width(lo,hi)
    if lo == -np.inf and hi == np.inf:
        return np.hypot(a,b)
    if lo == hi:
        return projection(a, b, lo)
    endpoints = np.maximum(projection(a, b, lo), projection(a, b, hi))
    # The interior maximizing direction is parallel to (a,b).
    # modulo pi identifies opposite directions for absolute projection.
    theta = np.arctan2(b, a)
    theta = np.where(theta > np.pi/2, theta-np.pi, theta)
    theta = np.where(theta < -np.pi/2, theta+np.pi, theta)
    inside = (np.arctan(lo) <= theta) & (theta <= np.arctan(hi))
    return np.where(inside, np.hypot(a,b), endpoints)


def draw(rng, size, d, law):
    if law == "gaussian":
        return rng.normal(size=(size,d.x.size))
    if law == "student3":
        return rng.standard_t(3, size=(size,d.x.size))/np.sqrt(3)
    if law == "hetero":
        return rng.normal(size=(size,d.x.size))*(.5+1.5*np.abs(d.z))
    raise ValueError("unknown error law")


def fit(d, error):
    # Regress the response minus the known true mean in simulations.
    n = d.x.size
    centered = error.mean(axis=1)
    slope = (error*d.z).mean(axis=1)
    resid = error-centered[:,None]-slope[:,None]*d.z
    s = np.sqrt(np.einsum("ij,ij->i", resid, resid)/(n-2))
    if np.any(s <= 0) or not np.isfinite(s).all():
        raise ValueError("residual standard deviation must be finite and positive")
    return centered*np.sqrt(n)/s, slope*np.sqrt(n)/s, s


def generate(d, law, seed, repetitions, *, include_error=False):
    if not 2 <= repetitions <= 2000000:
        raise ValueError("use between 2 and 2000000 repetitions")
    rng = np.random.default_rng(seed)
    chunks = []
    first = None
    # Bound the number of error variates resident at once.
    batch = max(1,min(1024,1000000//d.x.size))
    for offset in range(0, repetitions, batch):
        err = draw(rng,min(batch,repetitions-offset),d,law)
        if first is None:
            first = err[0].copy()
        chunks.append(np.column_stack(fit(d,err)))
    raw = np.vstack(chunks)
    y = 1.5-.75*d.x+first
    return (raw, y, first) if include_error else (raw, y)


def domain_scores(raw, z_point, intervals):
    a, b = raw[:,0], raw[:,1]
    yield "point", projection(a,b,z_point)
    for name, bounds in intervals:
        yield name, interval_score(a,b,*bounds)
    yield "line", np.hypot(a,b)


def summarize(d, raw, level, law, z_point, intervals):
    c = critical(d.x.size,level)
    if not np.isfinite(z_point):
        raise ValueError("point must be finite")
    rows = []
    intervals = list(intervals)
    widths = {"point":0., "line":math.pi,
              **{name:arc_width(*bounds) for name,bounds in intervals}}
    for name, score in domain_scores(raw,z_point,intervals):
        pass_t = score <= c["t"]
        pass_wh = score <= c["WH"]
        diff = pass_wh.astype(int)-pass_t
        row = {"domain":name, "reps":len(score)}
        for method, event in [("t",pass_t),("WH",pass_wh)]:
            rate = event.mean()
            row[method+"_hits"] = int(event.sum())
            row[method+"_rate"] = float(rate)
            row[method+"_mcse"] = float(np.sqrt(rate*(1-rate)/len(score)))
            if law == "gaussian":
                row[method+"_exact"] = coverage(c[method],d.x.size-2,widths[name])
        k = calibrated(d.x.size-2,level,widths[name])
        hit = score <= k
        rate = float(hit.mean())
        row.update(restricted_critical=k, angle_radians=widths[name],
                   restricted_hits=int(hit.sum()), restricted_rate=rate,
                   restricted_mcse=math.sqrt(rate*(1-rate)/len(hit)),
                   restricted_width_over_WH=k/c["WH"],
                   restricted_only_vs_t=int(np.sum(hit & ~pass_t)),
                   wh_only_vs_restricted=int(np.sum(pass_wh & ~hit)))
        if law == "gaussian":
            row["restricted_exact"] = coverage(k,d.x.size-2,widths[name])
        row.update(wh_only=int((diff==1).sum()), t_only=int((diff==-1).sum()),
                   gain=float(diff.mean()), paired_se=float(diff.std(ddof=1)/np.sqrt(len(diff))))
        rows.append(row)
    se_at_point = float(raw[:,2].mean()*np.hypot(1,z_point)/np.sqrt(d.x.size))
    return {"critical":c, "width_ratio":c["WH"]/c["t"],
            "mean_full_width_at_point":{m:2*k*se_at_point for m,k in c.items()},
            "domains":rows}


def example(d, y, raw_row, level, xs, first_error=None):
    a,b,s = raw_row
    n = len(y)
    c = critical(n,level)
    out = []
    for x in xs:
        z = d.standardize(x)
        displayed_x = d.center if x is None else float(x)
        truth = 1.5-.75*displayed_x
        deviation = s*(a+b*z)/np.sqrt(n)
        fitted = truth+deviation
        se = s*np.hypot(1,z)/np.sqrt(n)
        relative_bounds = {m:[deviation-k*se,deviation+k*se] for m,k in c.items()}
        out.append({"x":displayed_x,"x_offset":d.offset(x),"z":z,
                    "mean":truth,"fit":fitted,"fit_minus_mean":deviation,
                    "limits_minus_mean":relative_bounds,
                    **{m:[truth+lo,truth+hi] for m,(lo,hi) in relative_bounds.items()}})
    result = {"x":d.x.tolist(),"x_anchor":d.anchor,"center_offset":d.center_offset,
              "y":y.tolist(),"s":float(s),"estimates":out}
    if first_error is not None:
        recovered = y-(1.5-.75*d.x)
        result.update(error=first_error.tolist(),
                      max_abs_error_lost_in_y=float(np.max(np.abs(first_error-recovered))))
    return result
