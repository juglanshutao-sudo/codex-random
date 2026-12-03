"""Recalibrate the frozen primary experiment or explore known pulse widths."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path

import numpy as np
from scipy.special import ndtr

from study import BUDGETS, GAPS, interval, simulate, write_json
from valley import METHODS, NBIN, decide, evaluate

PRIMARY = Path(__file__).parent / "results"
WIDTHS = (2., 3.5, 5.)
WIDTH_SEED = 260205


def reference_cutoffs(scores, ties):
    """Independent standard-library order statistic on (score, uniform tie)."""
    k = math.ceil((len(ties) + 1) * .95)
    return {m: list(sorted(zip(scores[:, j].tolist(), ties.tolist()))[k-1])
            for j, m in enumerate(METHODS)}


def format_rates(keys, scores, ties, cuts):
    return [[*keys, method, *interval(decide(scores[:, j], ties, cuts[method]))]
            for j, method in enumerate(METHODS)]


def write_table(path, header, rows):
    with path.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def audit(out):
    out.mkdir(parents=True, exist_ok=True)
    frozen = json.loads((PRIMARY/"thresholds.json").read_text())
    with gzip.open(PRIMARY/"trials.csv.gz", "rt") as f:
        rows = list(csv.DictReader(f))
    budget = np.array([int(r["budget"]) for r in rows])
    cohort = np.array([int(r["cohort"]) for r in rows])
    gaps = np.array([int(r["gap"]) for r in rows])
    widths = np.array([float(r["sigma"]) for r in rows])
    scores = np.array([[float(r[m]) for m in METHODS] for r in rows])
    u = np.array([float(r["tie"]) for r in rows])
    rates = []
    for n in BUDGETS:
        cal = (budget == n) & (cohort == 0)
        cuts = reference_cutoffs(scores[cal], u[cal])
        if cuts != frozen[str(n)]:
            raise ValueError(f"frozen cutoffs disagree with calibration rows at budget {n}")
        for w in WIDTHS:
            group = (budget == n) & (cohort == 1) & (widths == w)
            rates.extend(format_rates([n, w, 0, "frozen"], scores[group], u[group], cuts))

    a, b, tie, *_ = simulate(120, 0, 8000, 91)
    new_scores = np.vstack([evaluate(a[i:i+250],b[i:i+250])[0] for i in range(0,len(tie),250)])
    fresh = reference_cutoffs(new_scores, tie)
    for gap in (0, *GAPS):
        group = (budget == 120) & (cohort > 0) & (gaps == gap)
        for label, cuts in (("fresh8000",fresh),("frozen",frozen["120"])):
            rates.extend(format_rates([120, "pooled", gap, label], scores[group], u[group], cuts))
    write_json(out/"fresh_thresholds.json",fresh)
    write_table(out/"audit_rates.csv",["budget","sigma","gap","calibration","method","triggers","n","rate","lo95","hi95"],rates)


def fixed_width(budget, width_index, gap, cohort, size):
    seeds = np.random.SeedSequence([WIDTH_SEED,budget,width_index,gap,cohort]).spawn(3)
    rng, split, tie = [np.random.default_rng(s) for s in seeds]
    edges = np.arange(NBIN+1)-rng.uniform(14.5,17.5,(size,1))
    sigma = WIDTHS[width_index]
    mass = np.diff(ndtr((edges-gap/2)/sigma) + ndtr((edges+gap/2)/sigma), axis=1)
    counts = rng.poisson(12/NBIN + budget*mass/mass.sum(axis=1, keepdims=True))
    a = split.binomial(counts,.5)
    return a, counts-a, tie.random(size)


def width_study(out):
    out.mkdir(parents=True, exist_ok=True)
    mixed = json.loads((PRIMARY/"thresholds.json").read_text())
    thresholds, rates, resolution = {}, [], []
    with (out/"width_scores.csv.gz").open("wb") as f, gzip.GzipFile(filename="",mode="wb",fileobj=f,mtime=0) as gz, io.TextIOWrapper(gz,newline="") as text:
        raw = csv.writer(text)
        raw.writerow(["budget","sigma","gap","cohort","id","tie",*METHODS])
        for budget in BUDGETS:
            thresholds[str(budget)] = {}
            for index, width in enumerate(WIDTHS):
                curves = {(key,m):[] for key in ("mixed","width") for m in METHODS}
                for cohort, gap, size in [(0,0,999),(1,0,600)]+[(2,g,400) for g in GAPS]:
                    a,b,u = fixed_width(budget,index,gap,cohort,size)
                    score, _ = evaluate(a,b)
                    raw.writerows([budget,width,gap,cohort,i,u[i],*score[i]] for i in range(size))
                    if cohort == 0:
                        specific = reference_cutoffs(score,u)
                        thresholds[str(budget)][str(width)] = specific
                        continue
                    for key, cuts in (("mixed",mixed[str(budget)]),("width",specific)):
                        group = format_rates([budget,width,gap,key],score,u,cuts)
                        rates.extend(group)
                        if gap:
                            for row in group:
                                curves[(key,row[4])].append((gap,row[7]))
                for (key,method), curve in curves.items():
                    first = next((gap for i,(gap,_) in enumerate(curve)
                                  if all(p >= .8 for _,p in curve[i:])),None)
                    resolution.append([budget,width,key,method,first])
    write_json(out/"width_thresholds.json",thresholds)
    write_table(out/"width_rates.csv",["budget","sigma","gap","calibration","method","triggers","n","rate","lo95","hi95"],rates)
    write_table(out/"width_resolution.csv",["budget","sigma","calibration","method","first_gap"],resolution)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study",choices=["audit","width"])
    cli.add_argument("--out",required=True,type=Path)
    args = cli.parse_args()
    (audit if args.study == "audit" else width_study)(args.out)
