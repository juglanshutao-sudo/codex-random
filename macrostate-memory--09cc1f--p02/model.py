"""Exact and sampled predictions for deterministic observations of a finite chain."""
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
    q = p[np.ix_(idx, idx)]
    system = q.T - np.eye(len(q))
    system[-1] = 1
    target = np.zeros(len(q))
    target[-1] = 1
    rho = np.zeros(len(p))
    rho[idx] = np.linalg.solve(system, target)
    if (rho < -1e-12).any() or not np.allclose(rho @ p, rho, atol=1e-11, rtol=0):
        raise ValueError("stationary distribution is numerically ill-conditioned")
    rho = np.maximum(rho, 0)
    return rho / rho.sum()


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
    return np.divide(counts, total, out=np.zeros_like(counts, dtype=float), where=total > 0)


def cross_entropy(joint, conditional):
    conditional = np.broadcast_to(conditional, joint.shape)
    used = joint > 0
    return float(-np.sum(joint[used] * np.log(conditional[used])))


def theory(joint):
    one, two = normalize_counts(joint.sum(0)), normalize_counts(joint)
    loss1, loss2 = cross_entropy(joint, one), cross_entropy(joint, two)
    return {"order1": loss1, "order2": loss2, "cmi": loss1-loss2}


def stationary_diagnostics(p, g):
    rho = stationary(p)
    obs = indicators(g)
    mass = rho @ obs
    lag1 = normalize_counts((obs.T * rho) @ p @ obs)
    lag2 = normalize_counts((obs.T * rho) @ (p @ p) @ obs)
    gap = abs(lag2 - lag1 @ lag1)
    exits = p @ obs
    spread = max(np.ptp(exits[g == a], axis=0).max() for a in set(g))
    return {"stationary": rho.tolist(), "positive_groups": (mass > 0).tolist(),
            "lag1": lag1.tolist(), "lag2": lag2.tolist(),
            "ck_max": float(gap[mass > 0].max()), "exit_spread": float(spread),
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
