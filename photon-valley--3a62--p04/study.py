"""Run the fixed protocol and emit paired per-trial records, decisions and intervals."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr
from scipy.stats import binomtest

from valley import NBIN, METHODS, cutoff, decide, describe, evaluate

BUDGETS = (48, 120)
GAPS = (4, 6, 8, 10, 12)
SEED = 260204


def simulate(budget, gap, size, cohort):
    seeds = np.random.SeedSequence([SEED, budget, gap, cohort]).spawn(3)
    draws, split, random_tie = [np.random.default_rng(s) for s in seeds]
    center = 16 + draws.uniform(-1.5, 1.5, size=(size, 1))
    width = draws.choice([2, 3.5, 5], size=(size,1)) if gap == 0 else np.full((size,1), 2.)
    edges = np.arange(NBIN+1)-center
    profile = (np.diff(ndtr((edges-gap/2)/width),axis=1)
               + np.diff(ndtr((edges+gap/2)/width),axis=1))
    mean = 12/NBIN + budget * profile / profile.sum(axis=1,keepdims=True)
    counts = draws.poisson(mean)
    a = split.binomial(counts,.5)
    return a, counts-a, random_tie.random(size), center.ravel(), width.ravel()


def interval(mask):
    count, size = int(mask.sum()), len(mask)
    lo, hi = binomtest(count, size).proportion_ci(method="wilson")
    return [count, size, count/size, float(lo), float(hi)]


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+"\n")


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    thresholds, example = {}, None
    summary, pairs = [], []
    # Deterministic gzip metadata and float representation preserve exact replay.
    with (out/"trials.csv.gz").open("wb") as handle, gzip.GzipFile(filename="", mode="wb", fileobj=handle, mtime=0) as gz, io.TextIOWrapper(gz, newline="") as stream:
        raw = csv.writer(stream)
        raw.writerow(["budget","cohort","gap","id","center","sigma","counts_A","counts_B","tie",*METHODS])
        for budget in BUDGETS:
            for cohort, gap, size in [(0,0,999),(1,0,1000)]+[(2,g,500) for g in GAPS]:
                a,b,u,centers,widths = simulate(budget, gap, size, cohort)
                scores, _ = evaluate(a,b)
                if cohort == 0:
                    thresholds[str(budget)] = {name:cutoff(scores[:,j],u) for j,name in enumerate(METHODS)}
                cuts = thresholds[str(budget)]
                detected = np.stack([decide(scores[:,j],u,cuts[name]) for j,name in enumerate(METHODS)], axis=1)
                for j, name in enumerate(METHODS):
                    summary.append([budget,cohort,gap,name,*interval(detected[:,j])])
                for i in range(size):
                    raw.writerow([budget,cohort,gap,i,centers[i],widths[i],
                                  " ".join(map(str,a[i]))," ".join(map(str,b[i])),u[i],*scores[i]])
                if cohort == 2 and gap == 8:
                    for j in (1,2):
                        up = int(sum(detected[:,0] & ~detected[:,j]))
                        down = int(sum(~detected[:,0] & detected[:,j]))
                        # Percentile paired bootstrap generated from the discordance table.
                        rng = np.random.default_rng([SEED,budget,j,331])
                        boot = rng.multinomial(size, [up/size,down/size,1-(up+down)/size],size=20000)
                        low, high = np.quantile((boot[:,0]-boot[:,1])/size,[.025,.975])
                        pairs.append([budget,gap,METHODS[j],size,up,down,(up-down)/size,low,high])
                    disagreement = np.flatnonzero(detected[:,0] != detected[:,1])
                    if example is None and len(disagreement):
                        i = int(disagreement[0])
                        example = {"budget":budget,"gap":gap,"id":i,**describe(a[i],b[i],float(u[i]),cuts)}
    for file, header, rows in [
        ("rates.csv",["budget","cohort","gap","method","triggers","n","rate","lo95","hi95"],summary),
        ("paired.csv",["budget","gap","comparator","n","cross_only","other_only","difference","lo95","hi95"],pairs)
    ]:
        with (out/file).open("w",newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(rows)
    write_json(out/"thresholds.json", thresholds)
    write_json(out/"disagreement.json", example)
    resolution = {}
    for budget in BUDGETS:
        resolution[str(budget)] = {}
        for method in METHODS:
            curve = [row for row in summary if row[:2]==[budget,2] and row[3]==method]
            resolution[str(budget)][method] = next((row[2] for i,row in enumerate(curve)
                                                    if all(x[6]>=.8 for x in curve[i:])),None)
    write_json(out/"resolution.json", resolution)
    print(json.dumps(resolution))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for this experiment's results")
    run(parser.parse_args().out)
