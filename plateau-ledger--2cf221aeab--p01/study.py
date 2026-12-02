"""A fully crossed, paired comparison. Model/condition choices are fixed."""
import csv
import json
from math import fsum
from pathlib import Path
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
from calibration import calibrate, predict


def truth(curve, x):
    if curve == "ramp":
        return x
    if curve == "shelf":
        return min(x,0.3) + max(0,x-0.7)
    return x - 0.65 * max(0, 1 - abs(x-0.65)/0.15)


def trial(curve, sigma, seed):
    train = Random(2*seed)
    test = Random(2*seed+1)
    rows = []
    for i in range(24):
        x = i/23
        for _ in range(2+i%5):
            rows.append((x, truth(curve,x)+train.gauss(0,sigma)))
    levels, models, _ = calibrate(rows)
    # At measured levels and all intermediate midpoints. Four fresh readings per x.
    grid = [i/46 for i in range(47)]
    clean = [truth(curve,x) for x in grid]
    noisy = [[v+test.gauss(0,sigma) for _ in range(4)] for v in clean]
    for method, fitted in models.items():
        estimated = [predict(levels,fitted,x) for x in grid]
        square = [(a-b)**2 for a,b in zip(estimated,clean)]
        yield dict(curve=curve,sigma=sigma,seed=seed,method=method,
                   clean_mse=fsum(square)/47, level_mse=fsum(square[::2])/24,
                   between_mse=fsum(square[1::2])/23,
                   noisy_mse=fsum((a-b)**2 for a,rep in zip(estimated,noisy) for b in rep)/(4*47))


def summarize(rows):
    comparisons = []
    for curve in ("ramp","shelf","dip"):
        for sigma in (0.015,0.12):
            group = {m: {r["seed"]:r for r in rows if (r["curve"],r["sigma"],r["method"]) ==
                         (curve,sigma,m)} for m in ("pava","means","running")}
            for baseline in ("means","running"):
                for metric in ("clean_mse","noisy_mse"):
                    diffs = [r[metric]-group[baseline][s][metric] for s,r in group["pava"].items()]
                    comparisons.append(dict(curve=curve,sigma=sigma,baseline=baseline,metric=metric,
                                            median_difference=median(diffs), minimum=min(diffs),maximum=max(diffs),
                                            wins=sum(d < 0 for d in diffs),ties=diffs.count(0),pairs=len(diffs)))
    primary = [r for r in comparisons if r["curve"] != "dip" and r["metric"]=="clean_mse"]
    return dict(protocol="plateau-ledger-study/1",seed_ids=list(range(32)),
                hypothesis_supported=all(r["median_difference"]<0 for r in primary),
                comparisons=comparisons)


def write_study(out):
    out = Path(out)
    if out.exists():
        raise ValueError("experiment output already exists; choose a new directory")
    rows = [r for curve in ("ramp","shelf","dip") for sigma in (0.015,0.12)
            for seed in range(32) for r in trial(curve,sigma,seed)]
    summary = summarize(rows)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)/"results"
        stage.mkdir()
        with (stage/"trials.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        (stage/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
        stage.rename(out)
    return summary
