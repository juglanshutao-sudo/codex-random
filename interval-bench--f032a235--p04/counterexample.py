"""Paired intervention on each prior and numerical resolution in the ten reversal cases."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from intervals import posterior, beta_difference
from study import save_rows


def investigate(data, out):
    with (data/"cells.csv").open() as f:
        observed = [r for r in csv.DictReader(f) if r["method"] == "borrow"
                    and ("reversal" in r["scenario"] or r["scenario"] == "extreme")]
    lock = json.loads((data/"choice.json").read_text())
    rows, sensitivity = [], []
    with np.load(data/"counts.npz") as raw:
        for index in sorted({int(r["index"]) for r in observed}):
            targets = sorted((r for r in observed if int(r["index"]) == index),key=lambda r:int(r["line"]))
            n0,n1 = (np.array([int(r[k]) for r in targets]) for k in ("n0","n1"))
            truth = np.array([float(r["delta"]) for r in targets])
            x0,x1 = np.moveaxis(raw[f"case{index:02}"].astype(np.int64),1,0)
            rates0,rates1 = x0/n0,x1/n1
            old = [posterior(x0,n0,cap) for cap in (None,lock["cap"])]
            new = [posterior(x1,n1,cap) for cap in (None,lock["cap"])]
            for label,o,k in [("neither",0,0),("old_only",1,0),("new_only",0,1),("both",1,1)]:
                lo,hi = beta_difference(old[o],new[k],lock["alpha"])
                hit=(lo<=truth)&(truth<=hi)
                if label == "neither":
                    independent=hit.copy()
                for j,r in enumerate(targets):
                    d=hit[:,j].astype(int)-independent[:,j]
                    shift0=float((old[o].mean[:,j]-rates0[:,j]).mean())
                    shift1=float((new[k].mean[:,j]-rates1[:,j]).mean())
                    rows.append(dict(scenario=r["scenario"],line=j+1,arm_borrowing=label,
                        reps=len(d),delta=truth[j],hits=int(hit[:,j].sum()),coverage=hit[:,j].mean(),
                        width=(hi[:,j]-lo[:,j]).mean(),shift_old=shift0,shift_new=shift1,
                        shift_delta=shift1-shift0,cap_old=(old[o].strength[:,j]==lock["cap"]).mean(),
                        cap_new=(new[k].strength[:,j]==lock["cap"]).mean(),gained=int((d==1).sum()),
                        lost=int((d==-1).sum()),paired_change=d.mean(),paired_se=d.std(ddof=1)/np.sqrt(len(d))))
            # Last iteration is the full model; compare against the main report and refine its grid.
            fine_lo,fine_hi = beta_difference(old[1],new[1],lock["alpha"],grid=2048)
            refined=(fine_lo<=truth)&(truth<=fine_hi)
            for j,r in enumerate(targets):
                hits=int(hit[:,j].sum())
                assert hits == int(r["hits"])
                endpoint_change = max(abs(fine_lo[:,j]-lo[:,j]).max(),abs(fine_hi[:,j]-hi[:,j]).max())
                assert endpoint_change <= 2/512+1e-12
                sensitivity.append(dict(scenario=r["scenario"],line=j+1,reps=len(hit),
                    coarse_hits=hits,fine_hits=int(refined[:,j].sum()),
                    coarse_coverage=hit[:,j].mean(),fine_coverage=refined[:,j].mean(),
                    changed_membership=int((refined[:,j]!=hit[:,j]).sum()),
                    coarse_width=(hi[:,j]-lo[:,j]).mean(),fine_width=(fine_hi[:,j]-fine_lo[:,j]).mean(),
                    max_endpoint_change=endpoint_change))
    out.mkdir(parents=True,exist_ok=True)
    save_rows(out/"arm_ablation.csv",rows)
    save_rows(out/"grid_sensitivity.csv",sensitivity)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    investigate(args.data,args.out)
