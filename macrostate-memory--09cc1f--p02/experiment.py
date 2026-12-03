"""Paired train/test evaluation, with analytical risk on the same episode design."""
import numpy as np
from model import (counts, cross_entropy, ensemble_triples, filter_loss,
                   normalize_counts, sample, stationary_diagnostics, theory)


def example_histories(joint):
    probs = normalize_counts(joint)
    best = None
    for b in range(len(joint)):
        for a in range(len(joint)):
            for other in range(a):
                if min(joint[a,b].sum(), joint[other,b].sum()) <= 0:
                    continue
                diff = abs(probs[a,b] - probs[other,b])
                k = int(diff.argmax())
                if best is None or diff[k] > best["difference"]:
                    best = {"histories": [[other,b], [a,b]], "next_group": k,
                            "probabilities": [float(probs[other,b,k]), float(probs[a,b,k])],
                            "history_masses": [float(joint[other,b].sum()), float(joint[a,b].sum())],
                            "difference": float(diff[k])}
    return best


def one_seed(p, g, rho, lengths, seed, horizon=25, test_episodes=192, archive=None):
    if seed < 0 or not lengths or min(lengths) < 1 or min(horizon, test_episodes) < 1:
        raise ValueError("seed must be nonnegative and sampling budgets positive")
    train_stream, test_stream = np.random.SeedSequence(seed).spawn(2)
    max_n = max(lengths)
    train = sample(p, g, rho, (max_n+horizon-1)//horizon, horizon,
                   np.random.default_rng(train_stream))
    test = sample(p, g, rho, test_episodes, horizon, np.random.default_rng(test_stream))
    if archive is not None:
        archive[0][:] = np.packbits(train, axis=-1)
        archive[1][:] = np.packbits(test, axis=-1)
    k = int(g.max()+1)
    frequency = counts(test, k)/(horizon*test_episodes)
    joint = ensemble_triples(p, g, rho, [1]*horizon)
    oracle = filter_loss(p, g, rho, test)
    rows = []
    for n in lengths:
        data = counts(train, k, n)
        q1 = normalize_counts(data.sum(0)+.5)
        q2 = normalize_counts(data+.5)
        one, two = cross_entropy(frequency, q1), cross_entropy(frequency, q2)
        rows.append({"seed": seed, "n": n, "loss1": one, "loss2": two, "gain": one-two,
                     "filter": oracle, "population1": cross_entropy(joint,q1),
                     "population2": cross_entropy(joint,q2),
                     "unseen_histories": int(np.count_nonzero(data.sum(2)==0))})
    return rows, {"first_training_path": train[0].tolist(), "first_test_path": test[0].tolist()}


def analyze(p, g, rho, lengths, seed, horizon=25, test_episodes=192, lags=(2,3)):
    joint = ensemble_triples(p,g,rho,[1]*horizon)
    rows, paths = one_seed(p,g,rho,lengths,seed,horizon,test_episodes)
    return {"matrix": p.tolist(), "groups": g.tolist(), "initial": rho.tolist(),
            "stationary_diagnostics": stationary_diagnostics(p,g,lags),
            "episode_horizon": horizon, "test_episodes": test_episodes,
            "exact_episode_triples": joint.tolist(), "exact_episode": theory(joint),
            "history_witness": example_histories(joint), "paired_scores": rows, **paths}
