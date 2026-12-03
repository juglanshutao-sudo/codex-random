"""Exact and sampled predictions for deterministic observations of a finite chain."""
from fractions import Fraction
import itertools
import numpy as np


def validate(matrix, groups):
    p = np.asarray(matrix, dtype=float)
    g = np.asarray(groups)
    if p.ndim != 2 or p.shape[0] != p.shape[1] or not 4 <= len(p) <= 12:
        raise ValueError("matrix must be square with 4 to 12 states")
    if not np.isfinite(p).all() or (p < 0).any() or not np.allclose(p.sum(1), 1, atol=1e-12, rtol=0):
        raise ValueError("matrix rows must be finite nonnegative probabilities summing to one")
    if g.shape != (len(p),) or not np.issubdtype(g.dtype, np.integer):
        raise ValueError("groups must contain one integer group label per state")
    if not 2 <= len(set(g)) <= 4 or sorted(set(g)) != list(range(len(set(g)))):
        raise ValueError("use 2 to 4 group labels numbered consecutively from zero")
    return p / p.sum(1, keepdims=True), g


def generated(mix, contrast, balance):
    if not 0 < mix <= 1 or not 0 <= contrast <= 1 or not 0 < balance < 1:
        raise ValueError("require 0 < mix <= 1, 0 <= contrast <= 1, 0 < balance < 1")
    p = np.empty((4, 4))
    for i, j in itertools.product(range(4), repeat=2):
        x, h = divmod(i, 2)
        y, k = divmod(j, 2)
        emit = balance + (2*h-1) * contrast * min(balance, 1-balance)
        p_one = .2*x + .8*emit
        p[i, j] = (p_one if y else 1-p_one) * (mix/2 + (1-mix)*(h == k))
    return validate(p, [0, 0, 1, 1])


def stationary(p):
    # Restrict the solve to the one closed class. Transient states have exact zero mass.
    reach = (p > 0) | np.eye(len(p), dtype=bool)
    for k in range(len(p)):
        reach |= reach[:, k, None] & reach[None, k, :]
    recurrent = np.array([np.all(~reach[i] | reach[:, i]) for i in range(len(p))])
    idx = np.flatnonzero(recurrent)
    if not reach[idx[0], idx].all():
        raise ValueError("matrix must have a unique stationary distribution")
    # Each binary64 input is an exact rational. Normalize each row in that
    # arithmetic to handle decimal input whose rounded entries sum near one.
    # Solve global balance plus unit mass without subtractive roundoff.
    size = len(idx)
    kernel = []
    for state in idx:
        row = [Fraction(float(p[state, j])) for j in idx]
        total = sum(row)
        kernel.append([value / total for value in row])
    system = [[kernel[j][i] - int(i == j) for j in range(size)] + [Fraction(0)]
              for i in range(size-1)]
    system.append([Fraction(1)] * (size+1))
    for col in range(size):
        pivot = next(row for row in range(col, size) if system[row][col])
        system[col], system[pivot] = system[pivot], system[col]
        divisor = system[col][col]
        system[col] = [x/divisor for x in system[col]]
        for row in range(size):
            if row != col and system[row][col]:
                factor = system[row][col]
                system[row] = [a-factor*b for a,b in zip(system[row],system[col])]
    rho = np.zeros(len(p))
    rho[idx] = [float(row[-1]) for row in system]
    if np.any(rho[idx] <= 0):
        raise ValueError("positive stationary mass is outside the floating-point output range")
    return rho


def initial_distribution(initial, p):
    if isinstance(initial, str):
        if initial == "stationary":
            return stationary(p)
        if initial == "point":
            return np.eye(1, len(p))[0]
        raise ValueError("initial must be stationary, point, or a probability vector")
    rho = np.asarray(initial, dtype=float)
    if rho.shape != (len(p),) or not np.isfinite(rho).all() or (rho < 0).any() or abs(rho.sum()-1) > 1e-12:
        raise ValueError("invalid initial distribution")
    return rho/rho.sum()


def indicators(g):
    return np.eye(max(g)+1)[g]


def triples(p, g, rho):
    obs = indicators(g)
    incoming = (obs.T * rho) @ p
    return np.einsum("aj,jb,jc->abc", incoming, obs, p @ obs)


def ensemble_triples(p, g, rho, weights):
    # weights[t] counts observed triples starting at position t across episodes.
    average = np.zeros_like(rho)
    for weight in weights:
        average += weight*rho
        rho = rho @ p
    return triples(p, g, average / sum(weights))


def normalize_counts(counts):
    total = counts.sum(axis=-1, keepdims=True)
    return np.divide(counts, total, out=np.zeros_like(counts, dtype=np.result_type(counts, float)), where=total > 0)


def cross_entropy(joint, conditional):
    conditional = np.broadcast_to(conditional, joint.shape)
    used = joint > 0
    return float(-np.sum(joint[used] * np.log(conditional[used])))


def conditional_information(joint):
    # KL from the joint distribution to its conditionally independent coupling.
    # Each cell contributes x log(x/y) - x + y. The expansion at x=y
    # avoids subtracting two almost equal conditional entropies.
    actual = joint.astype(np.longdouble)
    pair = actual.sum(0)
    expected = actual.sum(2, keepdims=True) * normalize_counts(pair)
    mass = expected > 0
    if np.any((actual > 0) & ~mass):
        raise ValueError("conditional information is outside numerical range")
    x, y = actual[mass], expected[mass]
    relative = (x-y)/y
    terms = y.copy()
    close = np.abs(relative) < .0001
    u = relative[close]
    terms[close] = y[close]*u**2*(.5-u/6+u**2/12-u**3/20)
    far = (x > 0) & ~close
    terms[far] = x[far]*(np.log(x[far])-np.log(y[far]))-x[far]+y[far]
    return float(terms.sum())


def theory(joint):
    one, two = normalize_counts(joint.sum(0)), normalize_counts(joint)
    loss1, loss2 = cross_entropy(joint, one), cross_entropy(joint, two)
    return {"order1": loss1, "order2": loss2, "cmi": conditional_information(joint)}


def stationary_diagnostics(p, g, lags=(2, 3)):
    rho = stationary(p)
    obs = indicators(g)
    mass = rho @ obs
    lag1 = normalize_counts((obs.T * rho) @ p @ obs)
    lag2 = normalize_counts((obs.T * rho) @ (p @ p) @ obs)
    gap = abs(lag2 - lag1 @ lag1)
    scan = []
    for lag in dict.fromkeys(lags):
        if not 1 <= lag <= 64:
            raise ValueError("diagnostic lags must be integers from 1 to 64")
        direct = normalize_counts((obs.T * rho) @ np.linalg.matrix_power(p, lag) @ obs)
        predicted = np.linalg.matrix_power(lag1, lag)
        scan.append({"lag":lag, "direct":direct.tolist(), "one_step_power":predicted.tolist(),
                     "ck_max":float(np.abs(direct-predicted)[mass>0].max())})
    exits = p @ obs
    spread = max(np.ptp(exits[g == a], axis=0).max() for a in set(g))
    return {"stationary": rho.tolist(), "positive_groups": (mass > 0).tolist(),
            "lag1": lag1.tolist(), "lag2": lag2.tolist(),
            "ck_max": float(gap[mass > 0].max()), "exit_spread": float(spread), "lag_scan":scan,
            **theory(triples(p, g, rho))}


def sample(p, g, rho, episodes, horizon, rng):
    # Each row consumes adjacent random draws, preserving the prefix across budgets.
    draws = rng.random((episodes, horizon+2))
    states = np.empty(draws.shape, dtype=int)
    cdf = p.cumsum(1)
    cdf[:, -1] = 1
    init_cdf = rho.cumsum()
    init_cdf[-1] = 1
    states[:, 0] = np.searchsorted(init_cdf, draws[:, 0], side="right")
    for t in range(1, draws.shape[1]):
        states[:, t] = (draws[:, t, None] >= cdf[states[:, t-1]]).sum(1)
    return g[states]


def counts(series, k, budget=None):
    flat = ((series[:, :-2]*k + series[:, 1:-1])*k + series[:, 2:]).ravel()[:budget]
    return np.bincount(flat, minlength=k**3).reshape(k, k, k)


def filter_loss(p, g, rho, observations):
    """Condition on the first observation, score t>=2 on observed information only."""
    obs = indicators(g)
    rows = np.arange(len(observations))
    posterior = rho * (g == observations[:, 0, None])
    posterior /= posterior.sum(1, keepdims=True)
    total = 0.
    for t in range(1, observations.shape[1]):
        predicted = posterior @ p
        y = observations[:, t]
        odds = (predicted @ obs)[rows, y]
        if np.any(odds <= 0):
            raise ValueError("observed path has zero probability")
        if t >= 2:
            total -= np.log(odds).sum()
        posterior = predicted * (g == y[:, None]) / odds[:, None]
    return float(total / (len(rows)*(observations.shape[1]-2)))
