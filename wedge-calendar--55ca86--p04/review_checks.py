"""Reproduce V1 review cases. Exact rational oracle for small covariance examples."""
import argparse
import csv
from fractions import Fraction as Q
import gzip
import json
from pathlib import Path

import numpy as np

from study import NORMAL, Z, write_csv
from wedge import Calendar, Frame, inspect

ROOT = Path(__file__).resolve().parent


def solve(matrix, rhs):
    """Gauss-Jordan with exact rationals and several right-hand sides."""
    n = len(matrix)
    a = [list(row)+list(y) for row,y in zip(matrix,rhs)]
    for k in range(n):
        i = next(i for i in range(k,n) if a[i][k])
        a[k],a[i] = a[i],a[k]
        a[k] = [v/a[k][k] for v in a[k]]
        for i in range(n):
            if i != k:
                b = a[i][k]
                a[i] = [v-b*w for v,w in zip(a[i],a[k])]
    return [row[n:] for row in a]


def rational_oracle(cal, frame, switch):
    rho,decay = Q(str(cal.rho)), Q(str(cal.decay))
    v = [[(rho*decay**abs(t-s) if c==d else Q(0)) +
          ((1-rho)/int(cal.sizes[c,t]) if i==j else Q(0))
          for j,(d,s) in enumerate(frame.cells)] for i,(c,t) in enumerate(frame.cells)]
    periods = sorted(set(frame.p.tolist()))
    design = [[Q(int(p==t)) for t in periods]+[Q(int(p+1>=switch[c]))] for c,p in frame.cells]
    weighted = solve(v, design)
    gram = [[sum(r[i]*s[j] for r,s in zip(design,weighted)) for j in range(len(design[0]))]
            for i in range(len(design[0]))]
    target = [[Q(int(i==len(gram)-1))] for i in range(len(gram))]
    coef = [r[0] for r in solve(gram, target)]
    return 1/coef[-1], [sum(a*b for a,b in zip(row,coef)) for row in weighted]


def precision_tests(cfg):
    rows = []
    cases = [
        ("service", cfg, "A shutdown"),
        *[(f"service-rho-{r}",dict(cfg, icc=r, size=10**9), "A shutdown")
          for r in (.99999,.9999999,.99999999)],
        ("two-clusters",dict(clusters=["a","b"], periods=3, switch=[2,3], icc=.9999999999999999,
                             size=10**9), "complete"),
        ("unequal-decay-missing-period",dict(cfg,icc=.99999999,decay=.999999999,
             size=[[1000000000-73*i-435*p for p in range(5)] for i in range(4)],
             masks={"complete":[],"p1":[[k,1] for k in cfg["clusters"]]}), "p1")]
    for name,data,mask in cases:
        cal = Calendar(data)
        f = Frame(cal,cal.masks[mask])
        v,weights = rational_oracle(cal,f,cal.switch)
        result = inspect(cal,mask,"period")
        actual = [r["weight"] for r in result["cell_weights"]]
        werr = max(abs(a-float(b)) for a,b in zip(actual,weights))
        ierr = abs(result["information"]/float(v)-1)
        assert werr < 1e-10 and ierr < 1e-10, (name,werr,ierr)
        rows.append(dict(case=name, mask=mask, icc=cal.rho, decay=cal.decay,
                         exact_information_numerator=str(v.numerator), exact_information_denominator=str(v.denominator),
                         exact_info_float=float(v), reported_info=result["information"], relative_error=ierr,
                         max_weight_error=werr, numerical_backend=result["numerical_backend"]))
    return rows


def private_trends(cal):
    results = []
    for mask in ["A shutdown", "complete"]:
        frame = Frame(cal, cal.masks[mask])
        fitted, w = frame.fit(cal.switch)
        if mask == "A shutdown":
            source = "V1 stored errors, seed 417"
            with gzip.open(ROOT/"evidence/v1/draws.csv.gz","rt") as stream:
                keys = [f"error.{cal.names[c]}.p{p+1}" for c,p in frame.cells]
                noise = np.array([[float(row[k]) for k in keys] for row in csv.DictReader(stream)])
        else:
            source = "independent 4000 full draws, seed 418"
            noise = np.random.default_rng(418).standard_normal((4000,len(w)))@frame.factor.T
        for c,label in enumerate(cal.names):
            bias = float(w @ (.24*frame.p*(frame.c==c)))
            se = fitted["se"]
            errors = bias + noise @ w
            p = np.mean(abs(errors) <= Z*se)
            results.append(dict(mask=mask, drift_cluster=label, slope=.24, period_origin=1, true_effect=.25,
                                analytic_bias=bias, analytic_se=se, empirical_bias=np.mean(errors),
                                empirical_se=np.std(errors,ddof=1), bias_mcse=np.std(errors,ddof=1)/np.sqrt(len(errors)),
                                analytic_coverage=NORMAL.cdf(Z-bias/se)-NORMAL.cdf(-Z-bias/se),
                                replicates=len(errors), covered=int(np.sum(abs(errors)<=Z*se)), empirical_coverage=p,
                                coverage_mcse=np.sqrt(p*(1-p)/len(errors)), source=source))
    assert results[3]["covered"]==3352
    assert abs(results[3]["analytic_bias"]+.21496932515337447)<1e-10
    assert abs(results[0]["analytic_bias"]) < 1e-10
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    dest=parser.parse_args().out
    dest.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((ROOT/"demo/service.json").read_text())
    write_csv(dest/"precision.csv",precision_tests(cfg))
    write_csv(dest/"private-trends.csv",private_trends(Calendar(cfg)))
    print("PASS: six exact rational comparisons including the 28.674% regression; eight private trend scenarios.")
