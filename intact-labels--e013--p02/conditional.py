"""Enumerate 70 actual cluster assignments given one frozen set of outcomes."""
import argparse
from collections import Counter
import csv
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np

from experiment import THRESHOLDS, design, distributions

FORMS = ("continuous","rounded","binary")
GROUPS = list(itertools.combinations(range(8),4))


def transformed(y, form):
    if form == "rounded":
        return np.rint(y)
    if form == "binary":
        return (y >= 0).astype(float)
    return y


def enumerate_fixed(y, clusters, people):
    c, p, tol, exponent = distributions(y[None,:,:],clusters,people)
    observed = np.abs(c[0])
    cutoff = observed - tol[0]
    ct = 70 - np.searchsorted(np.sort(observed),cutoff,side="left")
    pt = len(people) - np.searchsorted(np.sort(np.abs(p[0])),cutoff,side="left")
    return np.ldexp(observed,exponent[0]),ct,pt


def write_audit(source, output, rhos, reps, forms):
    with np.load(source) as saved:
        available = saved["rhos"].tolist()
        outcomes = saved["y"]
    if rhos is None:
        rhos = available
    if reps is None:
        reps = list(range(min(50,outcomes.shape[1])))
    if (any(r not in available for r in rhos) or
        any(i < 0 or i >= outcomes.shape[1] for i in reps)):
        raise ValueError("Requested rho or replicate is absent from the archive.")
    if any(len(set(items)) != len(items) for items in (rhos, reps, forms)):
        raise ValueError("Select each level, replicate, and transform just once.")
    if outcomes.shape[2:] != (8,2):
        raise ValueError("Expected eight clusters of two individuals.")
    output.mkdir(parents=True,exist_ok=True)
    clusters, people = design(8), design(16)
    summary = {"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
               "rhos":rhos,"reps":reps,"forms":forms,"denominator":70,"strata":[]}
    with (output/"assignments.csv").open("w",newline="") as af, (output/"fixed_cases.csv").open("w",newline="") as cf:
        aw = csv.writer(af)
        aw.writerow(["rho","rep","form","assignment","treated","abs_difference","cluster_tail","person_tail"])
        cw = csv.writer(cf)
        columns = [f"{method}_{t}" for t in THRESHOLDS for method in ("cluster","person")]
        cw.writerow(["rho","rep","form","distinct_outcomes","min_cluster_tail","min_person_tail",*columns])
        for rho in rhos:
            for form in forms:
                distributions_by_cutoff = {col: Counter() for col in columns}
                for rep in reps:
                    y = transformed(outcomes[available.index(rho),rep],form)
                    stat, ct, pt = enumerate_fixed(y,clusters,people)
                    for i, group in enumerate(GROUPS):
                        aw.writerow([rho,rep,form,i," ".join(map(str,group)),float(stat[i]),ct[i],pt[i]])
                    row = []
                    for threshold_name, (num,den) in THRESHOLDS.items():
                        for method, tails, denominator in (("cluster",ct,70),("person",pt,12870)):
                            rejected = int(np.count_nonzero(tails * den <= num * denominator))
                            row.append(rejected)
                            distributions_by_cutoff[f"{method}_{threshold_name}"][rejected] += 1
                    cw.writerow([rho,rep,form,len(np.unique(y)),ct.min(),pt.min(),*row])
                summary["strata"].append({"rho":rho,"form":form,"reject_sign_histogram":
                                          {k:dict(sorted(v.items())) for k,v in distributions_by_cutoff.items()}})
    (output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(f"{len(rhos)*len(forms)*len(reps)} fixed cases, {70*len(rhos)*len(forms)*len(reps)} actual assignments")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source",type=Path,default=Path("evidence/v1/outcomes.npz"))
    ap.add_argument("--out",type=Path,default=Path("evidence/v3"))
    ap.add_argument("--rho",nargs="+",type=float)
    ap.add_argument("--rep",nargs="+",type=int)
    ap.add_argument("--form",nargs="+",choices=FORMS,default=list(FORMS))
    args = ap.parse_args()
    try:
        write_audit(args.source,args.out,args.rho,args.rep,args.form)
    except ValueError as error:
        ap.error(str(error))
