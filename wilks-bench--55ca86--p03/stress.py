"""Paired stress experiments for representative selection and shared instrument bias."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import binom

from study import exact_interval, paired_difference, write_csv
from wilks import plan


def uniform_cdf(x):
    return min(1., max(0., x))


def device_quantile(p, d):
    # Equal mixture of U[-d,1-d] and U[d,1+d], 0 <= d <= 1/2.
    if p < d:
        return 2*p-d
    if p > 1-d:
        return 2*p-1+d
    return p


def simulate(b, m, rank, rho, d, trials, seed):
    rng = np.random.default_rng(seed)
    groups = []
    for start in range(0, trials, 256):
        n = min(256, trials-start)
        values = rng.random((n,b,m))
        shared = rng.random((n,b,1))
        values = np.where(rng.random((n,b,1)) < rho, shared, values)
        fixed = values[:,:,0]
        common = np.where(rng.integers(2, size=(n,1)), d, -d)
        separate = np.where(rng.integers(2, size=(n,b)), d, -d)
        def order(samples):
            return np.partition(samples, rank-1, axis=1)[:,rank-1]
        choices = [order(fixed), order(values.min(axis=2)), order(values.max(axis=2)),
                   order(fixed + separate), order(fixed + common)]
        groups.append(np.column_stack(choices))
    return np.vstack(groups)


def reference(b, m, rank, rho, d, p):
    def attainment(t):
        return float(binom.cdf(rank-1, b, t))

    def session(q):
        return .5*sum(attainment(uniform_cdf(q+s)) for s in (-d, d))

    q_device = device_quantile(p, d)
    # Source column, endpoint adjustment, true quantile, exact attainment.
    return {
        "fixed": (0, 0, p, attainment(p)),
        "chosen_min": (1, 0, p, attainment(rho*p + (1-rho)*(1-(1-p)**m))),
        "chosen_max": (2, 0, p, attainment(rho*p + (1-rho)*p**m)),
        "independent_device": (3, 0, q_device, attainment(p)),
        "shared_device": (4, 0, q_device, session(q_device)),
        "shared_latent": (4, 0, p, session(p)),
        "bounded_latent": (4, d, p, session(p-d)),
    }


def run(args):
    design = plan(args.batches)
    rank = design["rank"]
    if rank is None:
        raise ValueError(f"95/95 design requires {design['additional_batches']} additional independent batches")
    raw = simulate(args.batches, args.repeats, rank, args.rho, args.bias, args.trials, args.seed)
    cases = reference(args.batches, args.repeats, rank, args.rho, args.bias, .95)
    results, flags = [], {}
    for name, (column, delta, q, exact) in cases.items():
        values = raw[:,column] + delta
        yes = values >= q
        flags[name] = yes
        hits = int(yes.sum())
        mc = hits/args.trials
        lo, hi = exact_interval(hits, args.trials)
        se = math.sqrt(exact*(1-exact)/args.trials)
        assert abs(mc-exact) <= 5*se+1e-12, (name, exact, mc)
        results.append(dict(method=name, true_q=q, hits=hits, trials=args.trials, rate=mc,
                            ci_low=lo, ci_high=hi, analytic=exact, mean_limit=float(values.mean()),
                            mc_standard_errors=(mc-exact)/se if se else 0))
    assert np.all(~flags["fixed"] | flags["bounded_latent"])
    if args.rho==1 or args.repeats==1:
        assert np.array_equal(raw[:,0], raw[:,1]) and np.array_equal(raw[:,0], raw[:,2])
    if args.bias==0:
        assert np.array_equal(raw[:,0], raw[:,3]) and np.array_equal(raw[:,0], raw[:,4])
    pairs = []
    for a, b in [("chosen_min", "fixed"), ("chosen_max", "fixed"), ("shared_device","independent_device"),
                 ("shared_latent","fixed"), ("bounded_latent","shared_latent")]:
        pairs.append(dict(method=a, baseline=b, **paired_difference(flags[a],flags[b])))
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out/"rates.csv", results)
    write_csv(out/"pairs.csv", pairs)
    np.savez_compressed(out/"orders.npz", orders=raw)
    config = {k:v for k,v in vars(args).items() if k!="out"}
    config.update(content=.95, confidence=.95, rank=rank, numpy=np.__version__,
                  columns=["fixed","chosen_min","chosen_max","independent_offset","shared_offset"])
    (out/"settings.json").write_text(json.dumps(config, indent=2)+"\n")
    return results


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--batches", type=int, default=60)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--rho", type=float, default=.5)
    p.add_argument("--bias", type=float, default=.10)
    p.add_argument("--trials", type=int, default=30000)
    p.add_argument("--seed", type=int, default=17913)
    args=p.parse_args()
    if args.repeats<1 or args.trials<1 or args.seed<0 or not 0<=args.rho<=1 or not 0<=args.bias<=.5:
        p.error("positive repeats/trials, nonnegative seed, 0<=rho<=1, 0<=bias<=.5 required")
    try:
        rows=run(args)
    except ValueError as error:
        p.error(str(error))
    for row in rows:
        print(f"{row['method']:20}  exact {row['analytic']:8.3%}   observed {row['rate']:8.3%}")
