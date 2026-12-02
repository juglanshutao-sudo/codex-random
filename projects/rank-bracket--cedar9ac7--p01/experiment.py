"""Paired recovery experiment. The tournament is the independent replication."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.special import expit
from scipy.stats import t

from rank import components, fit, pair_credit

CONDITIONS = {"sparse": 0.10, "primary": 0.25, "dense": 0.70, "complete": 1.0, "pools": None}
PENALTIES = (0.1, 1.0, 10.0)
N = 16


def tournament(seed, trial):
    streams = np.random.SeedSequence([seed,trial]).spawn(3)
    skill_rng, mask_rng, game_rng = (np.random.default_rng(s) for s in streams)
    skill = skill_rng.normal(size=N)
    left,right = np.triu_indices(N,1)
    mask = mask_rng.random(len(left))
    wins = game_rng.binomial(5,expit(skill[left] - skill[right]))
    return skill, mask, wins


def observations(name, mask, outcomes):
    left,right = np.triu_indices(N,1)
    probability = CONDITIONS[name]
    keep = left//8 == right//8 if probability is None else mask < probability
    w = np.zeros((N,N), dtype=int)
    w[left[keep],right[keep]] = outcomes[keep]
    w[right[keep],left[keep]] = 5-outcomes[keep]
    return w


def measure(seed, count):
    left,right = np.triu_indices(N,1)
    for trial in range(count):
        truth, mask, outcomes = tournament(seed, trial)
        for name in CONDITIONS:
            w = observations(name, mask, outcomes)
            labels = components(w)
            same = labels[left] == labels[right]
            for lam in PENALTIES:
                score,rate = fit(w,lam)
                bt,base = pair_credit(truth,score), pair_credit(truth,rate)
                row = dict(trial=trial,schedule=name,penalty=lam,games=int(w.sum()),
                           components=len(set(labels)),isolates=int(((w+w.T).sum(axis=1)==0).sum()),
                           ridge_accuracy=bt.mean(),rate_accuracy=base.mean(),gain=(bt-base).mean())
                for prefix, keep in (("within",same),("across",~same)):
                    row.update({prefix+"_pairs":int(keep.sum()),prefix+"_ridge_credit":bt[keep].sum(),
                                prefix+"_rate_credit":base[keep].sum()})
                yield row


def summarize(rows):
    cells = []
    for name in CONDITIONS:
        for lam in PENALTIES:
            cell = [r for r in rows if r["schedule"]==name and r["penalty"]==lam]
            delta = np.array([r["gain"] for r in cell])
            gain = delta.mean()
            width = t.ppf(.975,len(cell)-1)*delta.std(ddof=1)/np.sqrt(len(cell))
            out = dict(schedule=name,penalty=lam,trials=len(cell),mean_gain=gain,
                       paired_ci95=[gain-width,gain+width],ridge_accuracy=np.mean([r["ridge_accuracy"] for r in cell]),
                       rate_accuracy=np.mean([r["rate_accuracy"] for r in cell]),
                       connected_fraction=np.mean([r["components"]==1 for r in cell]))
            for prefix in ("within","across"):
                count = sum(r[prefix+"_pairs"] for r in cell)
                for model in ("ridge","rate"):
                    out[prefix+"_"+model] = sum(r[prefix+"_"+model+"_credit"] for r in cell)/count if count else None
            cells.append(out)
    primary = next(r for r in cells if r["schedule"]=="primary" and r["penalty"]==1)
    return {"primary_supported":bool(primary["mean_gain"]>.02 and primary["paired_ci95"][0]>0), "cells":cells}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path,help="new or empty directory")
    p.add_argument("--trials",type=int,default=120)
    p.add_argument("--seed",type=int,default=20261201)
    args = p.parse_args()
    if args.trials < 2 or args.seed < 0:
        p.error("at least two trials and nonnegative seed required")
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        p.error("output path must be new or empty")
    rows = list(measure(args.seed,args.trials))
    report = summarize(rows)
    report.update(seed=args.seed, trials=args.trials, players=N, games_per_pair=5)
    args.out.mkdir(parents=True,exist_ok=True)
    with (args.out/"trials.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    (args.out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(f"{len(rows)} trial-cells; primary_supported={report['primary_supported']}")

if __name__ == "__main__":
    main()
