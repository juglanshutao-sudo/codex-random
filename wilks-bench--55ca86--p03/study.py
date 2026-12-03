"""Paired Monte Carlo bench. All methods use the same latent records in a trial."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.special import ndtri
from scipy.stats import beta

from wilks import plan

P = GAMMA = .95
MARGINS = {"uniform": .1, "lognormal": 1., "bimodal": .25}


def quantile(u, margin):
    if margin == "uniform":
        return u
    if margin == "lognormal":
        return np.exp(.8 * ndtri(u))
    # 80% triangular on [0,1], 20% triangular on [2,3], each symmetric.
    local = np.clip(np.where(u < .8, u / .8, (u - .8) / .2), 0., 1.)
    triangle = np.where(local <= .5, np.sqrt(local / 2), 1 - np.sqrt((1 - local) / 2))
    return np.where(u < .8, 0., 2.) + triangle


def exact_interval(k, n, alpha=.05):
    return (float(beta.ppf(alpha / 2, k, n-k+1)) if k else 0.,
            float(beta.ppf(1-alpha / 2, k+1, n-k)) if k < n else 1.)


def paired_difference(a, b):
    # Simultaneous (Bonferroni) exact intervals on discordant-cell probabilities.
    plus, minus = int(np.sum(a & ~b)), int(np.sum(b & ~a))
    pl, pu = exact_interval(plus, len(a), .025)
    ml, mu = exact_interval(minus, len(a), .025)
    return dict(plus=plus, minus=minus, difference=(plus-minus) / len(a),
                ci_low=max(-1., pl-mu), ci_high=min(1., pu-ml))


def sample(batches, repeats, rho, trials, seed):
    rng = np.random.default_rng(seed)
    row_rank = plan(batches * repeats)["rank"]
    batch_rank = plan(batches)["rank"]
    if row_rank is None:
        raise ValueError("the proposed pooled baseline needs at least 59 rows")
    parts, trace = [], None
    for start in range(0, trials, 256):
        size = min(256, trials-start)
        independent = rng.random((size, batches, repeats))
        shared = rng.random((size, batches, 1))
        is_shared = rng.random((size, batches, 1)) < rho
        u = np.where(is_shared, shared, independent)
        if trace is None:
            trace = u[0].copy()
        pooled = u.reshape(size, -1)
        rows = np.partition(pooled, row_rank-1, axis=1)[:, row_rank-1]
        # For deficient designs retain maximum only as a counterexample.
        r = batch_rank or batches
        reps = np.partition(u[:, :, 0], r-1, axis=1)[:, r-1]
        parts.append(np.column_stack((rows, reps)))
    return np.concatenate(parts), trace, row_rank, batch_rank


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def evaluate(suff, margin, row_rank, batch_rank, tags):
    width = MARGINS[margin]
    truth = float(quantile(P, margin))
    # For these registered models, no true q_.95 is exactly a grid edge.
    assert not math.isclose(truth / width, round(truth / width), abs_tol=1e-12)
    reported_truth = math.floor(truth / width) * width
    candidates = {}
    for unit, column, rank in [("pooled", 0, row_rank), ("batch", 1, batch_rank)]:
        x = quantile(suff[:, column], margin)
        if rank is None:
            candidates["batch_max_diagnostic"] = (x, truth, "latent")
            continue
        lower = np.floor(x / width) * width
        candidates.update({unit + "_raw": (x, truth, "latent"),
                           unit + "_floor": (lower, truth, "latent"),
                           unit + "_upper": (lower + width, truth, "latent"),
                           unit + "_reported": (lower, reported_truth, "reported")})
    summary, pairs, flags = [], [], {}
    for name, (values, q, target) in candidates.items():
        flags[name] = values >= q
        k = int(flags[name].sum())
        lo, hi = exact_interval(k, len(values))
        summary.append(dict(**tags, margin=margin, method=name, target=target, true_q=q,
                            grid=width, hits=k, rate=k/len(values), ci_low=lo, ci_high=hi,
                            mean_limit=float(values.mean())))
    comparisons = [("pooled_floor", "pooled_raw"), ("pooled_upper", "pooled_floor")]
    if batch_rank is not None:
        comparisons += [("batch_raw", "pooled_raw"), ("batch_upper", "batch_floor"),
                        ("batch_upper", "batch_raw"), ("batch_upper", "pooled_floor")]
    for a, b in comparisons:
        change = paired_difference(flags[a], flags[b])
        delta = float(np.mean(candidates[a][0] - candidates[b][0]))
        pairs.append(dict(**tags, margin=margin, method=a, baseline=b, **change, mean_limit_delta=delta))
    if batch_rank and np.any(candidates["batch_upper"][0] < candidates["batch_raw"][0]):
        raise RuntimeError("cell upper edge below its latent order statistic")
    return summary, pairs


def run(out, trials, seed, designs, rhos):
    if len(set(designs)) != len(designs) or len(set(rhos)) != len(rhos):
        raise ValueError("each design and rho must be unique")
    out.mkdir(parents=True, exist_ok=True)
    summaries, pairs, raw, traces = [], [], {}, []
    for batches, repeats in designs:
        for rho in rhos:
            # Stable per cell even if the requested design order changes.
            rho_bits = np.array([rho], dtype="<f8").view("<u4").tolist()
            state = [seed, batches, repeats, *rho_bits]
            suff, trace, rr, br = sample(batches, repeats, rho, trials, state)
            # Float repr round-trips; preserve the published keys for 0 and 1.
            rho_text = repr(float(rho)).removesuffix(".0")
            tag = f"b{batches}_m{repeats}_rho{rho_text}"
            raw[tag] = suff
            for i, row in enumerate(trace):
                for j, latent in enumerate(row):
                    traces.append(dict(cell=tag, trial=0, batch=i+1, position=j+1, latent_uniform=latent))
            tags = dict(cell=tag, batches=batches, repeats=repeats, rho=rho,
                        trials=trials, pooled_rank=rr, batch_rank=br)
            for margin in MARGINS:
                s, d = evaluate(suff, margin, rr, br, tags)
                summaries.extend(s)
                pairs.extend(d)
    write_csv(out/"rates.csv", summaries)
    write_csv(out/"pairs.csv", pairs)
    write_csv(out/"first_trials.csv", traces)
    np.savez_compressed(out/"trial_orders.npz", **raw)
    metadata = dict(seed=seed, trials_per_cell=trials, designs=designs, rhos=rhos,
                    content=P, confidence=GAMMA, margins=MARGINS, numpy=np.__version__,
                    orders_columns=["pooled_order_uniform", "batch_order_uniform_or_max_diagnostic"])
    (out/"study.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return summaries


def parse_design(value):
    try:
        b, m = map(int, value.lower().split("x"))
        if b <= 0 or m <= 0 or b*m < 59:
            raise ValueError
        return b, m
    except ValueError:
        raise argparse.ArgumentTypeError("design is BxM, positive integers with at least 59 total rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261202)
    parser.add_argument("--trials", type=int, default=12000)
    parser.add_argument("--design", nargs="+", type=parse_design, default=[(60,1),(20,3),(60,3)])
    parser.add_argument("--rho", nargs="+", type=float, default=[0., .5, 1.])
    args = parser.parse_args()
    if args.seed < 0 or args.trials < 1 or any(not 0 <= r <= 1 for r in args.rho):
        parser.error("nonnegative seed, positive trials, and 0 ≤ rho ≤ 1 required")
    try:
        data = run(args.out, args.trials, args.seed, args.design, args.rho)
    except ValueError as error:
        parser.error(str(error))
    print(f"{len(data)} attainment estimates written to {args.out}")
