"""Exploratory allocation study for Gaussian parts with exact within-part copies."""
import argparse
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.stats import nct

from agreement import ENDPOINTS, METHODS, Z, PartMoments, intervals
from study import MU, TRUE, csv_rows, load_sample

DESIGNS = (("8x1", 8, 1), ("8x12", 8, 12), ("16x6", 16, 6),
           ("32x3", 32, 3), ("96x1", 96, 1), ("8xsign", 8, "sign"))
COMPARED = (*METHODS, "normal_exact")


@lru_cache(maxsize=128)
def pivot_quantiles(g):
    # Each column is a different population quantile. Rows are ordered for inversion.
    noncentrality = -np.array([-Z, Z]) * np.sqrt(g)
    return nct.ppf(np.array([.975, .025])[:, None], df=g-1, nc=noncentrality)


def exact_intervals(parts):
    if np.any(parts.within_ss != 0):
        raise ValueError("this Gaussian single-reading benchmark requires exact copies within every part")
    values = parts.means
    mean = values.mean()
    s = values.std(ddof=1)
    if s == 0 or not np.isfinite(s):
        raise ValueError("positive finite between-part variation is required for the Gaussian pivot")
    point = mean + np.array([-Z, Z]) * s
    lo, hi = mean - (s / np.sqrt(len(values))) * pivot_quantiles(len(values))
    return point, lo, hi


def run(out, seeds, trials, draws):
    if trials < 2 or draws < 2 or min(seeds)<0 or len(set(seeds)) != len(seeds):
        raise ValueError("use distinct nonnegative seeds and at least two trials/draws")
    out.mkdir(parents=True, exist_ok=True)
    # Keep interval information for all methods on the same experiment.
    records = np.empty((len(DESIGNS), len(seeds)*trials, len(COMPARED), 2, 3))
    counts = np.empty(records.shape[:2], dtype=int)
    for s, seed in enumerate(seeds):
        for trial in range(trials):
            unit = MU + np.random.default_rng([seed, trial, 0]).normal(size=96)
            k = s*trials + trial
            for d, (_, g, repeat_rule) in enumerate(DESIGNS):
                # All 8-part designs use the same first eight values and bootstrap draws.
                repeat = np.where(unit[:g] > MU, 8, 2) if repeat_rule == "sign" else repeat_rule
                ids = np.repeat(np.arange(g), repeat)
                p = PartMoments.from_pairs(ids, unit[ids], np.zeros(len(ids)))
                fit = intervals(p, np.random.default_rng([seed, trial, g, 1]), draws)
                fit["normal_exact"] = exact_intervals(p)
                counts[d,k] = len(ids)
                for j, method in enumerate(COMPARED):
                    records[d,k,j] = np.stack(fit[method], axis=-1)
    rows = []
    for d, (name, g, _) in enumerate(DESIGNS):
        for j, method in enumerate(COMPARED):
            for e, end in enumerate(ENDPOINTS):
                point, lo, hi = records[d,:,j,e].T
                hits = (lo <= TRUE[e]) & (TRUE[e] <= hi)
                coverage = hits.mean()
                rows.append(dict(design=name, parts=g, mean_pairs=counts[d].mean(), method=method,
                                 endpoint=end, trials=len(hits), hits=int(hits.sum()), coverage=coverage,
                                 mcse=np.sqrt(coverage*(1-coverage)/len(hits)),
                                 mean_width=(hi-lo).mean(), bias=(point-TRUE[e]).mean()))
    csv_rows(out/"allocation.csv",rows)
    diagnostics = {}
    for j in (2, 3):
        diagnostics[COMPARED[j]] = {
            name:float(np.max(np.abs(records[d,:,j] - records[0,:,j])))
            for d, (name, g, _) in enumerate(DESIGNS) if g == 8 and d > 0}
    np.savez_compressed(out/"allocation-trials.npz", estimates=records, pairs=counts)
    meta = dict(seeds=seeds, trials_per_seed=trials, bootstrap_draws=draws,
                design_order=[x[0] for x in DESIGNS], method_order=COMPARED, endpoint_order=ENDPOINTS,
                last_dimension=["point","ci_low","ci_high"], truth_um=TRUE.tolist(),
                copy_invariance_max_absolute_error_um=diagnostics)
    (out/"allocation.json").write_text(json.dumps(meta,indent=2)+"\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action",required=True)
    study = sub.add_parser("run",help="compare allocation of repeat readings")
    study.add_argument("--out",type=Path,required=True)
    study.add_argument("--trials",type=int,default=400)
    study.add_argument("--seeds",type=int,nargs="+",default=[811,1291])
    study.add_argument("--draws",type=int,default=399)
    exact = sub.add_parser("exact",help="assume independent normal parts with positive population SD and zero within-part error")
    exact.add_argument("file",type=Path)
    args=p.parse_args()
    try:
        if args.action=="run":
            run(args.out,args.seeds,args.trials,args.draws)
        else:
            point,low,high = exact_intervals(load_sample(args.file))
            for e, name in enumerate(ENDPOINTS):
                print(f"{name}: {point[e]:.6f} [{low[e]:.6f}, {high[e]:.6f}] um")
    except (OSError,ValueError) as exc:
        p.exit(2,f"Input error: {exc}\n")


if __name__ == "__main__":
    main()
