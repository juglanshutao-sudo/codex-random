"""Compare prospective survey policies under an explicit mean-effort budget."""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction
from pathlib import Path
import sys
from statistics import fmean

from analyze import checked_surveys
from experiment import ESTIMATORS, SEED

FIELDS = ("allowed","budget","travel_weight","policy","plots","estimator",
          "train_mean_cost","held_mean_cost","held_mae","held_over_budget","held_surveys")


def select_policy(rows, budget, travel, allowed):
    """Fit a policy only on even map IDs. Evaluate its chosen actions on odd IDs."""
    groups = defaultdict(lambda: ([],[]))
    for row in rows:
        design = row["design"]
        if allowed != "all" and design != allowed:
            continue
        plots = int(row["plots"])
        cost = plots + travel*float(row["route"])
        split = int(row["map_id"]) % 2
        for estimator in ESTIMATORS:
            key = (design,plots,estimator)
            groups[key][split].append((cost,float(row[estimator+"_ae"])))
    candidates = []
    for key,(training,held) in groups.items():
        if not training or not held:
            raise ValueError(f"both map splits are required for {key}")
        cost = fmean(v[0] for v in training)
        if cost <= budget:
            candidates.append((fmean(v[1] for v in training),cost,key))
    result=dict(allowed=allowed,budget=budget,travel_weight=travel)
    if not candidates:
        return dict(result,policy="none")
    _,cost,key=min(candidates)
    held=groups[key][1]
    return dict(result,policy=key[0],plots=key[1],estimator=key[2],train_mean_cost=cost,
                held_mean_cost=fmean(v[0] for v in held),held_mae=fmean(v[1] for v in held),
                held_over_budget=fmean(v[0]>budget for v in held),held_surveys=len(held))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw",type=Path,default=Path("evidence/surveys.csv.gz"))
    p.add_argument("--pattern",default="patch3"); p.add_argument("--boundary",default="torus")
    p.add_argument("--margin",default="heavy")
    p.add_argument("--budgets",nargs="+",default=["12","32","80","160"])
    p.add_argument("--weights",nargs="+",default=["0","1/4","1"])
    p.add_argument("--maps",type=int,default=32); p.add_argument("--reps",type=int,default=4)
    p.add_argument("--seed",type=int,default=SEED)
    args=p.parse_args()
    try:
        rows=[r for regime,_,_,_,r in checked_surveys(args.raw,args.maps,args.reps,args.seed)
              if regime[:3]==(args.boundary,args.pattern,args.margin)]
        if not rows: raise ValueError("no surveys match requested regime")
        budgets=[float(Fraction(v)) for v in args.budgets]
        weights=[float(Fraction(v)) for v in args.weights]
        if min(budgets)<=0 or min(weights)<0: raise ValueError("invalid budget or travel cost")
        writer=csv.DictWriter(sys.stdout,fieldnames=FIELDS,lineterminator="\n")
        writer.writeheader()
        for travel in weights:
            for budget in budgets:
                for allowed in ("nearest","stratified","uniform","all"):
                    writer.writerow(select_policy(rows,budget,travel,allowed))
    except (OSError,ValueError,ZeroDivisionError,KeyError) as error:
        p.exit(2,f"effort: {error}\n")

if __name__=="__main__":
    main()
