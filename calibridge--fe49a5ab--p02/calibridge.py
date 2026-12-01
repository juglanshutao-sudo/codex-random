"""Controlled held-out comparison of binary probability calibrators (standard library)."""
import argparse
from bisect import bisect_left, bisect_right
import csv
import hashlib
from itertools import accumulate
import json
import math
from pathlib import Path
import random
import statistics
import sys

SCORES = tuple((i + 0.5) / 41 for i in range(41))
SCENARIOS = ("stable", "tail_shift", "concept_shift", "calibrated", "folded")
METHODS = ("identity", "bins", "pav")
EPS = 0.01
MIN_INTERVAL_REPEATS = 30


def law(scenario, target):
    """Return target/source mass and E[Y|score], with common, ordered support."""
    weights = [1.0] * len(SCORES)
    truth = [0.2 + 0.6 * s for s in SCORES]
    if scenario == "calibrated" or (target and scenario == "concept_shift"):
        truth = list(SCORES)
    elif scenario == "folded":
        for i, score in enumerate(SCORES):
            if 0.25 <= score < 0.5:
                truth[i] = 0.8
            elif 0.5 <= score < 0.75:
                truth[i] = 0.2
    elif target and scenario == "tail_shift":
        weights = [1 + 8 * (2*s - 1)**2 for s in SCORES]
    total = sum(weights)
    return [w / total for w in weights], truth


def observations(scenario, size, seed, split):
    """Domain-separated PRNG streams; changing size extends the same stream."""
    key = f"Calibridge/1/{seed}/{split}".encode("ascii")
    rng = random.Random(int.from_bytes(hashlib.sha256(key).digest(), "big"))
    mass, truth = law(scenario, split == "test")
    distribution = list(accumulate(mass))
    for _ in range(size):
        i = min(bisect_right(distribution, rng.random()), len(mass)-1)
        yield i, int(rng.random() < truth[i])


def tally(samples):
    n = [0] * len(SCORES)
    h = n.copy()
    for i, y in samples:
        n[i] += 1
        h[i] += y
    return n, h


def pav(n, h):
    """Frequency-weighted least-squares isotonic fit, constant nearest-score extension."""
    observed = [i for i, count in enumerate(n) if count]
    if not observed:
        raise ValueError("PAV needs at least one calibration observation")
    blocks = []
    for rank, i in enumerate(observed):
        blocks.append((rank, rank, h[i], n[i]))
        while len(blocks) >= 2:
            a, b = blocks[-2:]
            if a[2]*b[3] <= b[2]*a[3]:
                break
            blocks[-2:] = [(a[0], b[1], a[2]+b[2], a[3]+b[3])]
    fitted = [0.0] * len(observed)
    for start, end, hits, total in blocks:
        fitted[start:end+1] = [hits / total] * (end-start+1)
    # Half-integer boundaries preserve the nearest observed grid point.
    # bisect_left assigns an exact midpoint to the lower point.
    boundaries = [(a+b)/2 for a,b in zip(observed, observed[1:])]
    return [fitted[bisect_left(boundaries, i)] for i in range(len(n))]


def histogram(n, h, nbins=8):
    totals, hits = [0]*nbins, [0]*nbins
    indices = [min(int(s*nbins), nbins-1) for s in SCORES]
    for i,b in enumerate(indices):
        totals[b] += n[i]
        hits[b] += h[i]
    return [hits[b]/totals[b] if totals[b] else s for b,s in zip(indices,SCORES)]


def metrics(pred, mass, truth, n, h):
    """Empirical scores use independent labels; regret integrates out target randomness."""
    brier = log_loss = regret = 0.0
    for p,w,q,count,hits in zip(pred,mass,truth,n,h):
        brier += hits*(1-p)**2 + (count-hits)*p*p
        p_log = max(EPS, min(1-EPS, p))
        log_loss -= hits*math.log(p_log) + (count-hits)*math.log1p(-p_log)
        regret += w*(p-q)**2
    return {"regret": regret, "held_brier": brier/sum(n), "held_log": log_loss/sum(n)}


def csv_write(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def simulate(out, sizes, seeds, test_size, seed_start=0):
    """Emit grouped raw counts, paired measurements and replicate-level contrasts."""
    out.mkdir(parents=True, exist_ok=False)
    seed_ids = range(seed_start, seed_start + seeds)
    run = {"schema": 1, "seeds": list(seed_ids), "fit_sizes": sizes,
           "test_size": test_size, "scenarios": SCENARIOS, "log_clip": EPS,
           "fixed_width_bins": 8, "grid_points": len(SCORES)}
    (out/"design.json").write_text(json.dumps(run, indent=2)+"\n", encoding="utf-8")
    trials, groups, contrasts = [], [], []
    for scene in SCENARIOS:
        mass, truth = law(scene, True)
        for size in sizes:
            pairs = {}
            for seed in seed_ids:
                n,h = tally(observations(scene, size, seed, "fit"))
                tn,th = tally(observations(scene, test_size, seed, "test"))
                key = {"scenario": scene, "n_fit": size, "seed": seed}
                for i in range(len(SCORES)):
                    groups.append(dict(key, level=i, fit_n=n[i], fit_ones=h[i],
                                       test_n=tn[i], test_ones=th[i]))
                estimates = {"identity": SCORES, "bins": histogram(n,h), "pav": pav(n,h)}
                measures = {}
                for method, pred in estimates.items():
                    measures[method] = metrics(pred, mass, truth, tn, th)
                    trials.append(dict(key, method=method, **measures[method]))
                for method, base in (("pav","identity"), ("bins","identity"), ("pav","bins")):
                    for metric, v in measures[method].items():
                        pairs.setdefault((method,base,metric), []).append(v-measures[base][metric])
            for (method,base,metric), values in pairs.items():
                mean = statistics.mean(values)
                se = statistics.stdev(values)/math.sqrt(seeds)
                contrasts.append({"scenario":scene, "n_fit":size, "method": method,
                                  "baseline":base, "metric":metric, "delta":mean, "mcse":se,
                                  "lo":mean-1.96*se if seeds >= MIN_INTERVAL_REPEATS else None,
                                  "hi":mean+1.96*se if seeds >= MIN_INTERVAL_REPEATS else None,
                                  "win_seeds":sum(v < 0 for v in values)})
    csv_write(out/"groups.csv", groups)
    csv_write(out/"trials.csv", trials)
    csv_write(out/"contrasts.csv", contrasts)
    return contrasts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="task", required=True)
    run = subs.add_parser("run", help="create a new directory of experiment evidence")
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--sizes", type=int, nargs="+", default=[32,1024])
    run.add_argument("--seeds", type=int, default=32)
    run.add_argument("--seed-start", type=int, default=0, help="first simulation seed (inclusive)")
    run.add_argument("--test-size", type=int, default=2048)
    sample = subs.add_parser("sample", help="replay exactly one labeled stream as CSV")
    sample.add_argument("scenario", choices=SCENARIOS)
    sample.add_argument("split", choices=("fit","test"))
    sample.add_argument("--seed", type=int, default=0)
    sample.add_argument("--size", type=int, default=32)
    args = parser.parse_args()
    if args.task == "sample":
        if args.size < 1 or args.seed < 0:
            parser.error("size must be positive and seed nonnegative")
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(["draw","level","score","label"])
        for j,(i,y) in enumerate(observations(args.scenario,args.size,args.seed,args.split)):
            writer.writerow([j,i,SCORES[i],y])
        return
    if min(args.sizes)<1 or len(set(args.sizes)) != len(args.sizes):
        parser.error("fit sizes must be distinct positive integers")
    if args.seeds < 2 or args.test_size < 1:
        parser.error("at least two seeds and a positive test size are required")
    if args.seed_start < 0:
        parser.error("first seed must be nonnegative")
    try:
        rows = simulate(args.out,args.sizes,args.seeds,args.test_size,args.seed_start)
    except FileExistsError:
        parser.error("output path already exists; choose a fresh directory")
    print("Paired target Brier regret difference (PAV minus identity)")
    print("scenario        fit     mean delta     approximate 95% MC interval")
    for row in rows:
        if (row["method"],row["baseline"],row["metric"]) == ("pav","identity","regret"):
            interval = "insufficient repeats for normal approximation"
            if row["lo"] is not None:
                interval = f'[{row["lo"]:+.6f}, {row["hi"]:+.6f}]'
            print(f'{row["scenario"]:14s} {row["n_fit"]:4d} {row["delta"]:+13.6f}  {interval}')


if __name__ == "__main__":
    main()
