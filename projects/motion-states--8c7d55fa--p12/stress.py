"""Post-protocol extension: measure shift-level screening after observing overconfidence."""
import argparse
import csv
from pathlib import Path

import numpy as np

from calibration import calibrate, rank_shift
from engine import infer
from records import json_text, read_model, write_csv
from study import ROOT, compressor


def run(out, model_path, trials_path):
    out.mkdir(parents=True,exist_ok=False)
    rows = []
    for seed in range(701,740):
        x, _ = compressor(seed,192)
        rows.extend(dict(sequence=f"cal-{seed}",tick=t,value=float(v)) for t,v in enumerate(x))
    write_csv(out/"calibration.csv",["sequence","tick","value"],rows)
    ref = calibrate(model_path,out/"calibration.csv",out/"reference.json")
    model, _ = read_model(model_path)
    tests = []
    for condition,stay,shift in [("persistent",.91,0),("iid",1/3,0),("shifted",.91,6)]:
        for seed in [*range(401,413), *range(801,831)]:
            x, truth = compressor(seed,192,stay,shift)
            ll, posterior,_ = infer(model,x)
            rank,_ = rank_shift(-ll/len(x),len(x),ref["shifts"])
            tests.append(dict(condition=condition,seed=seed,cohort="original" if seed<800 else "fresh",negative_mean_ll=-ll/len(x),rank_p=rank,
                              alert=int(rank <= .1), accuracy=float(np.mean(posterior.argmax(axis=1)==truth))))
    write_csv(out/"screening.csv",list(tests[0]),tests)
    with trials_path.open() as f:
        trials = list(csv.DictReader(f))
    rng = np.random.default_rng(851)
    result = {}
    for condition in ("persistent","iid","shifted"):
        diffs = np.array([float(r["acc_map"])-float(r["acc_gmm"]) for r in trials if r["condition"]==condition])
        # Bootstrap the paired differences across whole shifts.
        boot = rng.choice(diffs,size=(10000,len(diffs)),replace=True).mean(axis=1)
        result[condition] = {"original_alerts_of_12":sum(r["alert"] for r in tests if r["condition"]==condition and r["cohort"]=="original"),
                             "fresh_alerts_of_30":sum(r["alert"] for r in tests if r["condition"]==condition and r["cohort"]=="fresh"),
                             "map_minus_gmm":float(diffs.mean()), "paired_percentile_interval":np.quantile(boot,[.025,.975]).tolist()}
    (out/"summary.json").write_text(json_text(result),encoding="utf-8")
    print(json_text(result))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--model",type=Path,default=ROOT/"evidence/demo/model.json")
    p.add_argument("--trials",type=Path,default=ROOT/"evidence/study/synthetic-trials.csv")
    args=p.parse_args()
    run(args.output,args.model,args.trials)
