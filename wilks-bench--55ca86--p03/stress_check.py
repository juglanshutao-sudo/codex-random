"""Audit saved stress-study trials, including a rational-arithmetic probability oracle."""
import argparse
import csv
import json
import math
from fractions import Fraction
from pathlib import Path

import numpy as np


def f(value):
    return Fraction(str(value))


def audit(root):
    params=json.loads((root/"settings.json").read_text())
    b,m,r=params["batches"],params["repeats"],params["rank"]
    rho,d,p=map(f,(params["rho"],params["bias"],params["content"]))
    with np.load(root/"orders.npz") as data:
        raw=data["orders"]
    assert raw.shape == (params["trials"],5)
    def cdf(q):
        return max(0,min(1,q))
    def success(t):
        return sum(math.comb(b,j)*t**j*(1-t)**(b-j) for j in range(r))
    # Quantile from the right or left linear segment of the mixture CDF.
    qy = 2*p-d if p<d else (2*p-1+d if p>1-d else p)
    assert (cdf(qy-d)+cdf(qy+d))/2==p
    def common(q):
        return (success(cdf(q-d))+success(cdf(q+d)))/2
    cases=[
        ("fixed",0,0,p,success(p)),
        ("chosen_min",1,0,p,success(1-rho*(1-p)-(1-rho)*(1-p)**m)),
        ("chosen_max",2,0,p,success(rho*p+(1-rho)*p**m)),
        ("independent_device",3,0,qy,success(p)),
        ("shared_device",4,0,qy,common(qy)),
        ("shared_latent",4,0,p,common(p)),
        ("bounded_latent",4,d,p,common(p-d))]
    with (root/"rates.csv").open() as stream:
        rows={row["method"]:row for row in csv.DictReader(stream)}
    assert len(rows)==len(cases)
    flags, audit_rows={}, []
    for key,col,delta,q,truth in cases:
        yes=raw[:,col]+float(delta)>=float(q)
        row=rows[key]
        assert int(yes.sum())==int(row["hits"])
        assert math.isclose(float(truth),float(row["analytic"]),abs_tol=2e-14)
        flags[key]=yes
        audit_rows.append(dict(method=key,exact_rational_as_float=float(truth),recovered_hits=int(yes.sum())))
    with (root/"pairs.csv").open() as stream:
        pairs=list(csv.DictReader(stream))
    for row in pairs:
        a,b0=flags[row["method"]],flags[row["baseline"]]
        assert int((a & ~b0).sum())==int(row["plus"])
        assert int((b0 & ~a).sum())==int(row["minus"])
    return dict(rows=raw.shape[0], independent_probability_checks=len(cases),
                recovered_pair_counts=len(pairs), rates=audit_rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    args=parser.parse_args()
    print(json.dumps(audit(args.directory),indent=2))
