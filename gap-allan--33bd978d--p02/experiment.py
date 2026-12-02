"""Run the registered paired simulation and write its auditable outputs."""
import argparse
import csv
import gzip
import io
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from allan import estimates, oadev

N = 1024
BLOCK = 16
TAUS = (1, 2, 4, 8, 16, 32, 64, 128)
SEED = 3302082
COLUMNS = ("replicate", "noise", "loss", "tau_s", "method", "reference", "estimate",
           "method_pairs", "genuine_pairs", "complete_pairs")


def simulate(replicate, seed):
    # Independent streams make outages exogenous except for the explicit censoring test.
    gen = [np.random.default_rng(s) for s in np.random.SeedSequence(
        [seed, replicate]).spawn(5)]
    white = gen[0].normal(size=N)
    walk = np.cumsum(gen[1].normal(scale=0.08, size=N))
    eligible = np.arange(1, N//BLOCK)
    noisy_blocks = gen[2].choice(eligible, size=16, replace=False)
    blocks = np.arange(N)//BLOCK
    burst = np.isin(blocks, noisy_blocks)
    free_blocks = gen[3].choice(eligible, size=16, replace=False)
    scattered = np.zeros(N, dtype=bool)
    scattered[gen[4].choice(np.arange(BLOCK, N), size=256, replace=False)] = True
    curves = {"white": white, "walk_mix": white+walk, "burst": white*(1.0+3.0*burst)}
    masks = {"block": np.isin(blocks, free_blocks), "scatter": scattered}
    for name, y in curves.items():
        scenarios = masks if name != "burst" else {**masks, "informative": burst}
        for loss, mask in scenarios.items():
            yield name, loss, y*1e-9, mask


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(out, trials, seed):
    out.mkdir(parents=True, exist_ok=True)
    grouped = defaultdict(list)
    primary = []
    rows = []
    for rep in range(trials):
        for noise, loss, y, mask in simulate(rep, seed):
            observed = np.where(mask, np.nan, y)
            if rep == 0 and noise == "burst" and loss == "informative":
                write_csv(out/"example.csv", ("tick", "frequency"), (
                    {"tick": i, "frequency": "" if mask[i] else v} for i, v in enumerate(y)))
            for m in TAUS:
                truth, total = oadev(y, m)
                fitted = estimates(observed, m)
                genuine = fitted["contiguous"][1]
                for method, (value, pairs) in fitted.items():
                    rows.append((rep, noise, loss, m, method, truth,
                                 value if pairs else "", pairs, genuine, total))
                    grouped[noise, loss, m, method].append((value/truth, pairs, genuine, total))
                if noise == "white" and loss == "block" and m == 1:
                    strict = abs(fitted["contiguous"][0]/truth-1)
                    held = abs(fitted["hold"][0]/truth-1)
                    primary.append(strict-held)
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(rows)
    # mtime=0 keeps the distributed CSV byte-reproducible on replay.
    with (out/"trials.csv.gz").open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as packed:
            packed.write(buffer.getvalue().encode())
    summary = []
    for (noise, loss, m, method), values in grouped.items():
        ratio, pairs, genuine, total = np.array(values).T
        keep = np.isfinite(ratio)
        valid = ratio[keep]
        q = np.quantile(valid, [0.1, 0.5, 0.9]) if valid.size else [""]*3
        summary.append(dict(noise=noise, loss=loss, tau_s=m, method=method,
                            available=int(keep.sum()), records=trials,
                            ratio_p10=q[0], ratio_median=q[1], ratio_p90=q[2],
                            mean_abs_rel_error=np.mean(abs(valid-1)) if valid.size else "",
                            median_method_pairs=np.median(pairs), median_genuine_pairs=np.median(genuine),
                            complete_pairs=int(total[0])))
    write_csv(out/"summary.csv", list(summary[0]), summary)
    effects = np.asarray(primary)
    rng = np.random.default_rng(np.random.SeedSequence([seed, 700042]))
    # Replicates, rather than overlapping terms within a record, are the resampling units.
    bootstrap = rng.choice(effects, (5000, trials), replace=True).mean(axis=1)
    lo, hi = np.quantile(bootstrap, [0.025, 0.975])
    result = dict(seed=seed, records=trials, gates=N, cadence_s=1,
                  bootstrap_resamples=5000, trial_method_rows=len(rows),
                  estimand="mean paired absolute relative error, contiguous minus hold",
                  effect=float(np.mean(effects)), ci95=[float(lo), float(hi)],
                  decision="supports H1" if hi < 0 else "reversed" if lo > 0 else "inconclusive")
    (out/"result.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("evidence"))
    parser.add_argument("--trials", type=int, default=128)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    if not 2 <= args.trials <= 2048 or args.seed < 0:
        parser.error("use 2 to 2048 trials and a nonnegative integer seed")
    run(args.out, args.trials, args.seed)
