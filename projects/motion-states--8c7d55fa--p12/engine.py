"""Univariate Gaussian HMM and iid Gaussian mixture. NumPy only."""
from dataclasses import dataclass

import numpy as np


@dataclass
class GaussianHMM:
    initial: np.ndarray
    transition: np.ndarray
    mean: np.ndarray
    variance: np.ndarray

    def __post_init__(self):
        for name in vars(self):
            setattr(self, name, np.asarray(getattr(self, name), dtype=float))
        k = self.mean.size
        if not 1 <= k <= 12 or self.mean.shape != (k,) or self.initial.shape != (k,) or self.variance.shape != (k,) or self.transition.shape != (k, k):
            raise ValueError("模型维度不一致，支持 1 至 12 个状态")
        if not all(np.isfinite(a).all() for a in vars(self).values()) or np.any(self.variance <= 0):
            raise ValueError("模型参数必须有限，方差必须为正")
        for p in (self.initial, self.transition):
            if np.any(p < 0) or not np.allclose(p.sum(axis=-1), 1, atol=1e-10, rtol=0):
                raise ValueError("概率必须非负且和为 1")

    def ordered(self):
        idx = np.argsort(self.mean, kind="stable")
        return GaussianHMM(self.initial[idx], self.transition[np.ix_(idx, idx)], self.mean[idx], self.variance[idx])

    def to_dict(self):
        return {name: arr.tolist() for name, arr in vars(self).items()}


def emissions(model, values):
    x = np.asarray(values, dtype=float)
    if x.ndim != 1 or not len(x) or not np.isfinite(x).all():
        raise ValueError("观测必须为非空的一维有限数列")
    with np.errstate(over="ignore", invalid="ignore"):
        standardized = (x[:, None] - model.mean) / np.sqrt(model.variance)
        log_b = -.5 * (np.log(2 * np.pi) + np.log(model.variance) + standardized**2)
    if not np.isfinite(log_b).all():
        raise ValueError("观测量超出数值范围，请换用合适单位")
    return log_b


def log_probs(probability):
    with np.errstate(divide="ignore"):
        return np.log(probability)


def infer(model, values):
    """Return log likelihood, smoothed marginals, and expected transition counts."""
    b = emissions(model, values)
    offsets = b.max(axis=1)
    b -= offsets[:, None]
    log_a = log_probs(model.transition)
    forward = np.empty_like(b)
    scales = np.empty(len(b))
    forward[0] = log_probs(model.initial) + b[0]
    for t in range(len(b)):
        if t:
            forward[t] = np.logaddexp.reduce(forward[t-1, :, None] + log_a, axis=0) + b[t]
        scales[t] = np.logaddexp.reduce(forward[t])
        forward[t] -= scales[t]
    backward = np.zeros_like(b)
    for t in range(len(b)-2, -1, -1):
        backward[t] = np.logaddexp.reduce(log_a + b[t+1] + backward[t+1], axis=1)
        backward[t] -= np.max(backward[t])
    g = forward + backward
    g -= np.logaddexp.reduce(g, axis=1, keepdims=True)
    pairs = forward[:-1, :, None] + log_a + (b[1:] + backward[1:])[:, None, :]
    pairs -= np.logaddexp.reduce(np.logaddexp.reduce(pairs, axis=2), axis=1)[:, None, None]
    total = float(np.sum(scales + offsets))
    if not np.isfinite(total):
        raise ValueError("序列联合对数密度超出可表示范围")
    return total, np.exp(g), np.exp(pairs).sum(axis=0)


def viterbi(model, values):
    b = emissions(model, values)
    b -= b.max(axis=1, keepdims=True)
    log_a = log_probs(model.transition)
    score = log_probs(model.initial) + b[0]
    trace = np.zeros(b.shape, dtype=int)
    for t in range(1, len(b)):
        candidates = score[:, None] + log_a
        trace[t] = candidates.argmax(axis=0)
        score = candidates.max(axis=0) + b[t]
        score -= np.max(score)
    path = np.empty(len(b), dtype=int)
    path[-1] = score.argmax()
    for t in range(len(b)-1, 0, -1):
        path[t-1] = trace[t, path[t]]
    return path


def mixture_infer(model, values):
    weights = emissions(model, values) + log_probs(model.initial)
    log_dens = np.logaddexp.reduce(weights, axis=1)
    return float(log_dens.sum()), np.exp(weights - log_dens[:, None])


def normalize(values):
    return values / values.sum(axis=-1, keepdims=True)


def fit(sequences, k=3, seed=17, starts=3, max_iter=80, min_sd=.05, iid=False):
    """Each independent sequence contributes a fresh start and no boundary transition."""
    samples = [np.asarray(x, dtype=float) for x in sequences]
    if not samples or any(x.ndim != 1 or not len(x) or not np.isfinite(x).all() for x in samples):
        raise ValueError("每个训练班次必须含有限观测")
    x = np.concatenate(samples)
    if not 1 <= k <= 12 or len(np.unique(x)) < k:
        raise ValueError("状态数应为 1 至 12，且不能超过不同观测值数量")
    if k > 1 and not iid and max(map(len, samples)) < 2:
        raise ValueError("估计转移至少需要一个有连续观测的班次")
    if not np.isfinite(min_sd) or min_sd <= 0 or not 1 <= starts <= 64 or max_iter < 1 or seed < 0:
        raise ValueError("请检查方差下限、种子、重启次数和迭代次数")
    rng = np.random.default_rng(seed)
    spread = max(float(np.std(x)), min_sd)
    best_score = -np.inf
    histories = []
    for restart in range(starts):
        quantiles = (np.arange(k) + (rng.uniform(.15, .85, k) if restart else .5)) / k
        means = np.quantile(x, quantiles)
        p = np.full(k, 1/k)
        a = np.tile(p, (k, 1))
        if not iid:
            persistence = rng.uniform(.4, .9) if restart else .8
            a = persistence * np.eye(k) + (1-persistence)*a
        model = GaussianHMM(p, a, means, np.full(k, max(min_sd, spread/k)**2))
        history = []
        for step in range(max_iter + 1):
            if iid:
                score, posterior = mixture_infer(model, x)
            else:
                results = [infer(model, s) for s in samples]
                score = sum(result[0] for result in results)
                posterior = np.concatenate([result[1] for result in results])
            history.append(score)
            if score > best_score:
                best_score, best_model, best_restart = score, model, restart
            if step == max_iter or (step and score-history[-2] <= 1e-6*len(x)):
                break
            mass = posterior.sum(axis=0)
            active = mass > 1e-12
            means = model.mean.copy()
            means[active] = (posterior[:, active].T @ x) / mass[active]
            variances = model.variance.copy()
            variances[active] = (posterior[:, active] * (x[:, None]-means[active])**2).sum(axis=0) / mass[active]
            if iid:
                p = normalize(mass + 1e-9)
                a = np.tile(p, (k, 1))
            else:
                p = normalize(sum(result[1][0] for result in results) + 1e-9)
                a = normalize(sum(result[2] for result in results) + 1e-9)
            model = GaussianHMM(p, a, means, np.maximum(variances, min_sd**2))
        histories.append(history)
    return best_model.ordered(), {"log_likelihood": best_score, "best_restart": best_restart,
                                  "history": histories, "n": len(x), "sequences": len(samples)}
