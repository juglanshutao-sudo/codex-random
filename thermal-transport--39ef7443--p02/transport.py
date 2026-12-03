"""Small balanced, discrete quadratic optimal transport experiments in float64."""
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy import sparse
from scipy.optimize import linprog, minimize
from scipy.special import xlogy
from scipy.spatial.distance import cdist


@dataclass
class Clouds:
    x: np.ndarray
    a: np.ndarray
    y: np.ndarray
    b: np.ndarray

    def __post_init__(self):
        for coords, weights in [('x', 'a'), ('y', 'b')]:
            p = np.asarray(getattr(self, coords), dtype=float)
            m = np.asarray(getattr(self, weights), dtype=float)
            if (p.ndim != 2 or not 1 <= p.shape[0] <= 128 or p.shape[1] not in (1, 2)
                    or not np.isfinite(p).all() or np.abs(p).max() > 1e100):
                raise ValueError('coordinates must be finite n×d, n=1..128, d=1 or 2, |x|≤1e100')
            if m.shape != (len(p),) or not np.isfinite(m).all() or np.any(m <= 0):
                raise ValueError('masses must be finite, strictly positive, one per point')
            if abs(m.sum() - 1) > 1e-10:
                raise ValueError('each mass vector must sum to one (tolerance 1e-10)')
            setattr(self, coords, p)
            setattr(self, weights, m / m.sum())
        if self.x.shape[1] != self.y.shape[1]:
            raise ValueError('source and target dimensions differ')

    def costs(self):
        costs = [cdist(s, t, 'sqeuclidean') for s, t in
                 [(self.x, self.y), (self.x, self.x), (self.y, self.y)]]
        scale = sum(c.sum() * k for c, k in zip(costs, [2, 1, 1])) / (len(self.x)+len(self.y))**2
        return costs, float(scale or 1.)


FAMILIES = ('overlap', 'translation', 'fork', 'unequal', 'identity')
METHODS = ('kernel', 'log', 'continuation')


def make_clouds(family, dim, seed, n=24):
    if family not in FAMILIES or dim not in (1, 2) or n < 2:
        raise ValueError('invalid family, dimension or point count')
    rng = np.random.default_rng(seed)
    x, y = rng.normal(size=(2, n, dim)) * .38
    a = rng.uniform(.3, 1.7, n)
    b = rng.uniform(.3, 1.7, n)
    if family in ('translation', 'identity'):
        y = x.copy()
        b = a.copy()
        if family == 'translation':
            y[:, 0] += 1.5
    if family == 'fork':
        y[:, 0] += np.where(np.arange(n) < n//2, 2.5, -2.5)
    if family == 'unequal':
        x[n//2:, 0] += 4
        y[n//2:, 0] += 4
        a[:n//2] *= 40
        b[n//2:] *= 40
    return Clouds(x, a/a.sum(), y, b/b.sum())


def exact(cloud, cost):
    a, b = cloud.a, cloud.b
    if cloud.x.shape[1] == 1:
        ix, iy = np.argsort(cloud.x[:, 0]), np.argsort(cloud.y[:, 0])
        ax, by = np.r_[0., np.cumsum(a[ix])], np.r_[0., np.cumsum(b[iy])]
        mass = np.maximum(0., np.minimum(ax[1:, None], by[None, 1:]) -
                          np.maximum(ax[:-1, None], by[None, :-1]))
        return float((mass * cost[np.ix_(ix, iy)]).sum())
    n, m = cost.shape
    rows = sparse.kron(sparse.eye(n), np.ones((1, m)))
    cols = sparse.kron(np.ones((1, n)), sparse.eye(m))
    cost_scale = cost.max() or 1.
    # Make HiGHS absolute feasibility tolerance small in probability units.
    # Drop the redundant final column equation to avoid a spurious inconsistency.
    mass_scale = 2.**18
    rhs = np.r_[a, b[:-1]] * mass_scale
    constraints = sparse.vstack([rows, cols.tocsr()[:-1]])
    ans = linprog((cost/cost_scale).ravel(), A_eq=constraints, b_eq=rhs,
                  bounds=(0, None), method='highs',
                  options={'primal_feasibility_tolerance': 1e-10, 'dual_feasibility_tolerance': 1e-10})
    if not ans.success:
        raise RuntimeError(ans.message)
    plan = ans.x.reshape(n, m) / mass_scale
    if max(residual(plan, a, b), -plan.min()) > 1e-12:
        raise RuntimeError('LP failed feasibility audit')
    q = rounded(np.maximum(plan, 0.), a, b)
    upper = float((q * (cost/cost_scale)).sum())
    lower = dual_lower(cost/cost_scale, a, b, ans.eqlin.marginals[:n])
    if abs(upper-lower) > 1e-12:
        raise RuntimeError('LP failed feasible primal/dual audit')
    return upper*cost_scale


def dual_lower(c, a, b, f):
    # Alternating c-transforms project the potentials into the unregularized dual.
    g = np.min(c-f[:, None], axis=0)
    f = np.min(c-g[None, :], axis=1)
    return max(0., float(a@f+b@g))


def residual(p, a, b):
    return float(np.abs(p.sum(1)-a).sum() + np.abs(p.sum(0)-b).sum())


def rounded(p, a, b):
    tiny = np.finfo(float).tiny
    p = p * np.minimum(1., a / np.maximum(p.sum(1), tiny))[:, None]
    p *= np.minimum(1., b / np.maximum(p.sum(0), tiny))
    u, v = np.maximum(0., a - p.sum(1)), np.maximum(0., b - p.sum(0))
    if u.sum() and v.sum():
        p += np.outer(u/u.sum(), v)
    if residual(p, a, b) > 2e-12:
        raise ArithmeticError('rounding failed')
    return p


def lse(z, axis):
    mx = z.max(axis=axis, keepdims=True)
    return (mx + np.log(np.exp(z-mx).sum(axis=axis, keepdims=True))).squeeze(axis)


def objective(p, c, a, b, e):
    kl = xlogy(p, p).sum() - p.sum(1) @ np.log(a) - p.sum(0) @ np.log(b) - p.sum() + 1.
    return float((p*c).sum() + e*kl)


def audit(p, f, g, c, a, b, e, dual_mass=None):
    q = rounded(p, a, b)
    primal = objective(q, c, a, b, e)
    dual = float(a@f + b@g - e*((p.sum() if dual_mass is None else dual_mass)-1.))
    return dict(raw_linear=float((p*c).sum()), marginal_l1=residual(p, a, b),
                feasible_linear=float((q*c).sum()), primal=primal, dual=dual,
                gap=primal-dual, rounded_l1=residual(q, a, b))


def stages(method, e):
    return np.geomspace(1., e, 5) if method == 'continuation' and e < 1 else np.array([e])


def solve(c, a, b, e, budget, method, bounds_only=False):
    """Costs and epsilon normalized; budget B permits 2B+2 dense passes per term."""
    if method not in METHODS or not np.isfinite(e) or e <= 0 or budget < 8:
        raise ValueError('invalid solver, epsilon or budget')
    temps = stages(method, e)
    sweeps = budget - (len(temps)-1)//2
    blocks = np.full(len(temps), sweeps // len(temps))
    blocks[-1] += sweeps % len(temps)
    loga, logb = np.log(a), np.log(b)
    f, g = np.zeros_like(a), np.zeros_like(b)
    passes = 0
    k = None
    elapsed = None
    start = perf_counter()
    try:
        with np.errstate(over='raise', divide='raise', invalid='raise', under='ignore'):
            for t, count in zip(temps, blocks):
                passes += 1
                if method == 'kernel':
                    k = np.exp(-c/t)
                    v = b.copy()
                    for _ in range(count):
                        passes += 1
                        u = a / (k@v)
                        passes += 1
                        v = b / (k.T@u)
                else:
                    k = -c/t
                    for _ in range(count):
                        f = -t*lse(k + (logb+g/t)[None, :], 1)
                        g = -t*lse(k + (loga+f/t)[:, None], 0)
                        passes += 2
            passes += 1
            if method == 'kernel':
                p = (u[:, None]*k)*v
            else:
                p = np.exp(loga[:, None]+logb+(f[:, None]+g-c)/e)
            elapsed = perf_counter() - start
            # All subsequent work is diagnostic, including direct-domain dual reconstruction.
            if bounds_only:
                if method == 'kernel':
                    f = e*(np.log(u)-loga)
                q = rounded(p, a, b)
                return dict(status='ok', passes=passes, lower=dual_lower(c, a, b, f),
                            upper=float(np.sum(q*c)), seconds=perf_counter()-start)
            dual_mass = None
            if method == 'kernel':
                f, g = e*(np.log(u)-loga), e*(np.log(v)-logb)
                dual_mass = np.exp(loga[:, None]+logb+(f[:, None]+g-c)/e).sum()
            metrics = audit(p, f, g, c, a, b, e, dual_mass)
        status = 'ok'
    except FloatingPointError:
        if elapsed is None:
            elapsed = perf_counter() - start
            status = 'nonfinite'
        else:
            status = 'audit_nonfinite'
        metrics = {}
    zeros = int(np.count_nonzero(k == 0)) if method == 'kernel' and k is not None else 0
    return dict(status=status, passes=passes, zeros=zeros, seconds=elapsed, **metrics)


def reference(c, a, b, e):
    """Independent semi-dual L-BFGS reference. Certificate, not solver status, decides."""
    logb = np.log(b)
    def evaluate(g):
        z = (g[None, :]-c)/e + logb
        norm = lse(z, 1)
        p = a[:, None]*np.exp(z-norm[:, None])
        return -e*norm, p

    def loss(g):
        f, p = evaluate(g)
        return -(a@f + b@g), p.sum(0)-b

    result = minimize(loss, np.zeros_like(b), jac=True, method='L-BFGS-B',
                      options={'ftol': 1e-15, 'gtol': 1e-11, 'maxiter': 1200, 'maxls': 50})
    f, p = evaluate(result.x)
    metrics = audit(p, f, result.x, c, a, b, e)
    return dict(ref_primal=metrics['primal'], ref_dual=metrics['dual'],
                ref_linear=metrics['feasible_linear'], ref_gap=metrics['gap'],
                ref_certified=-1e-11 <= metrics['gap'] <= 1e-7, ref_steps=result.nit)
