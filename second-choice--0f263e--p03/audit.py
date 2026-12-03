"""Audit the frozen experiment for exposure support and alternative baselines."""
import argparse
import random
from pathlib import Path

from diagnostics import diagnose, symmetric_model
from model import draw, fit, naive, optimal, replay
from study import DEFAULT, bootstrap, read_design, train, write_csv


def models_from_training(counts, primary, willing):
    n = sum(r[0] for r in counts.values())
    fitted = fit(counts)
    a,b = fitted["p_A"],fitted["p_B"]
    candidates = {"naive":naive(counts)}
    if a is not None:
        candidates["both_no_switch"] = (a,b,0,0)
    pooled = symmetric_model(counts,fitted)
    if pooled is not None:
        candidates["symmetric"] = pooled
    if fitted["identified"]:
        candidates["exposure"] = (a,b,*fitted["switch"])
    candidates["full"] = (*[s/n for s in primary],*[w/s if s else 0 for w,s in zip(willing,primary)])
    return candidates, fitted


def trial(design, reg, rep, shelf):
    key = f"{design['seed']}|{reg['name']}|{rep}|"
    counts, primary, willing = train(reg,design["train_slots"],random.Random(key+"train"))
    models, fitted = models_from_training(counts,primary,willing)
    models["oracle"] = tuple(reg["prob"])
    rng = random.Random(key+"holdout")
    days = [[draw(rng,reg["prob"]) for _ in range(shelf.slots)] for _ in range(design["test_days"])]
    return counts,fitted,models,days


def audit(path, out):
    design,shelf = read_design(path)
    support,comparisons,report = [],[],[]
    for reg in design["regimes"]:
        name = reg["name"]
        diffs = {base:[] for base in ("naive","both_no_switch","symmetric")}
        for rep in range(design["replicates"]):
            counts,fitted,models,days = trial(design,reg,rep,shelf)
            for direction,info in diagnose(counts,fitted).items():
                bound = info["simultaneous_bound"] or [None,None]
                support.append(dict(regime=name,rep=rep,direction=direction,both=info["both_slots"],
                    single=info["single_slots"],single_sales=info["single_sales"],clipped=info["clipped"],
                    lo=bound[0],hi=bound[1],flags="|".join(info["warnings"])))
            if "exposure" not in models:
                continue
            decisions = {k:optimal(models[k],shelf)[0] for k in (*diffs,"exposure")}
            scores = {s:replay(days,s,shelf)["cost"] for s in set(decisions.values())}
            for base in diffs:
                delta = scores[decisions[base]]-scores[decisions["exposure"]]
                diffs[base].append(delta)
                comparisons.append(dict(regime=name,rep=rep,baseline=base,stock_A=decisions[base][0],
                    stock_B=decisions[base][1],baseline_cost=scores[decisions[base]],saving=delta))
        for base,delta in diffs.items():
            m,lo,hi = bootstrap(delta,random.Random(f"audit|{design['seed']}|{name}|{base}"))
            report.append(dict(regime=name,baseline=base,matched=len(delta),total=design["replicates"],
                               saving=m,lo95=lo,hi95=hi))
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/"support.csv",support)
    if comparisons:
        write_csv(out/"paired.csv",comparisons)
    write_csv(out/"baselines.csv",report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design",type=Path,default=DEFAULT)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    try:
        audit(args.design,args.out)
    except (OSError,ValueError,TypeError,KeyError) as e:
        parser.exit(2,f"error: {e}\n")
