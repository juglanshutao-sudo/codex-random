"""Fit a Gaussian-prior Bradley–Terry model to directional win counts."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.special import expit
from scipy.sparse.csgraph import connected_components


def read_league(obj):
    if not isinstance(obj, dict):
        raise ValueError("expected JSON object with players and series")
    names = obj.get("players")
    if not isinstance(names, list) or not 2 <= len(names) <= 256:
        raise ValueError("players must contain 2..256 names")
    if not all(isinstance(n, str) and n.strip() for n in names) or len(set(names)) != len(names):
        raise ValueError("invalid or duplicate player names")
    keys = {name: i for i, name in enumerate(names)}
    wins = np.zeros((len(names), len(names)), dtype=np.int64)
    records = obj.get("series")
    if not isinstance(records, list):
        raise ValueError("expected series list")
    for index, record in enumerate(records):
        if not isinstance(record, list) or len(record) != 3:
            raise ValueError(f"series[{index}]: expected [winner, loser, count]")
        a, b, count = record
        if not all(isinstance(x,str) and x in keys for x in (a,b)) or a == b:
            raise ValueError(f"series[{index}]: invalid contestants")
        if type(count) is not int or not 0 < count <= 10**6 or wins[keys[a],keys[b]] + count > 10**6:
            raise ValueError(f"series[{index}]: count must be positive; at most 1e6 wins per ordered pair")
        wins[keys[a],keys[b]] += count
    return names,wins


def components(wins):
    return connected_components(wins + wins.T, directed=False)[1]


def fit(wins, penalty=1.0):
    """Damped Newton solve. Ridge fixes the location of each component."""
    if not np.isfinite(penalty) or not 1e-6 <= penalty <= 1e6:
        raise ValueError("penalty must be finite and in [1e-6,1e6]")
    games = wins + wins.T
    victories = wins.sum(axis=1)
    theta = np.zeros(len(wins))

    def loss(scores):
        diff = scores[:, None] - scores
        return np.sum(wins * np.logaddexp(0.0, -diff)) + penalty * (scores @ scores) / 2

    for _ in range(80):
        prob = expit(theta[:, None] - theta)
        # Use the two tails directly. Subtracting row wins from a large
        # expected total loses nearly all precision for decisive contests.
        residual = wins * prob.T
        grad = (residual.T - residual).sum(axis=1) + penalty * theta
        weights = games * prob * prob.T
        hess = np.diag(weights.sum(axis=1) + penalty) - weights
        direction = np.linalg.solve(hess, grad)
        if np.max(np.abs(direction)) < 1e-10:
            return theta, (victories + 1) / (games.sum(axis=1) + 2)
        # Close to a minimum the objective decrease can round to zero.
        if np.max(np.abs(direction)) < 1e-5:
            theta -= direction
            continue
        before = loss(theta)
        step = 1.0
        while loss(theta - step * direction) > before - 1e-4 * step * (grad @ direction):
            step /= 2
            if step < 2**-32:
                raise RuntimeError("line search stalled")
        theta -= step * direction
    raise RuntimeError("Newton iteration did not converge")


def pair_credit(truth, scores):
    left, right = np.triu_indices(len(scores), 1)
    diff = scores[left] - scores[right]
    signs = np.where(np.abs(diff) <= 1e-9, 0, np.sign(diff))
    return (1 + np.sign(truth[left] - truth[right]) * signs) / 2


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--penalty", type=float, default=1.)
    args = p.parse_args(argv)
    try:
        names,wins = read_league(json.loads(args.manifest.read_text(encoding="utf8")))
        scores,rates = fit(wins, args.penalty)
    except (ValueError,OSError,RuntimeError) as exc:
        p.exit(2, f"rank: {exc}\n")
    labels = components(wins)
    rows = [{"name": names[i], "component": int(labels[i]), "games": int((wins+wins.T)[i].sum()),
             "ridge_score": float(scores[i]), "smoothed_win_rate": float(rates[i])}
            for i in sorted(range(len(names)),key=lambda k: (labels[k],-round(scores[k],9),names[k]))]
    print(json.dumps({"penalty":args.penalty, "ordering":"within each component; cross-component offsets are prior-dependent",
                      "players":rows},indent=2,ensure_ascii=False))

if __name__ == "__main__":
    main(sys.argv[1:])
