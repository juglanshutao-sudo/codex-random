"""Separate oracle for the V3 study. Only reads the published JSON and fixtures."""
import gzip
import json
import math
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).parent


def coefficient_pmf(p):
    # Multiply integer-coefficient generating polynomials before division.
    coeff = [1]
    scale = 1
    for x in map(F, p):
        a, b = x.numerator, x.denominator
        scale *= b
        coeff = [(b-a)*v+a*w for v,w in zip(coeff+[0], [0]+coeff)]
    return [float(F(v,scale)) for v in coeff]


def proposal_pmf(p, theta):
    a = math.exp(theta)
    out = [1.]
    for x in p:
        z = (1-x)+a*x
        yes,no = a*x/z,(1-x)/z
        out = [no*v+yes*w for v,w in zip(out+[0.],[0.]+out)]
    return out


def audit(path):
    r=json.load(gzip.open(path))
    spec=json.loads(r["input_json"],parse_float=D)
    spectra={c["name"]:c["probabilities"] for c in spec["cases"]}
    max_m2, max_theta = 0.,0.
    rows=[]
    for c in r["conditions"]:
        p=spectra[c["name"]]
        mass=coefficient_pmf(p)
        k=c["threshold"]
        probs=[float(x) for x in p]
        def objective(theta):
            qmass=proposal_pmf(probs,theta)
            return math.fsum(x*x/y for x,y in zip(mass[k:],qmass[k:]))
        for m in c["methods"].values():
            err=abs(objective(float(m["theta"]))/float(m["second_moment"])-1)
            max_m2=max(err,max_m2)
        # Independent objective-only ternary search, including the interval endpoints.
        left,right=0.,12.
        for _ in range(85):
            a=(2*left+right)/3
            b=(left+2*right)/3
            if objective(a) <= objective(b):
                right=b
            else:
                left=a
        optimal=c["methods"]["optimal"]
        delta=abs((left+right)/2-float(optimal["theta"]))
        max_theta=max(max_theta,delta)
        rows.append(dict(case=c["name"],k=k,rare=c["in_band"],
                         se_reduction=float(c["optimal_se_reduction"]),
                         optimal_sd_over_theory=float(optimal["sd_over_theory"]),
                         optimal_relative_bias=float(optimal["relative_bias"])))
    assert max_m2 < 1e-10 and max_theta < 2e-6
    return dict(cells=len(rows),checked_second_moments=5*len(rows),
                max_relative_m2_error=max_m2,max_absolute_theta_error=max_theta,rows=rows)


def run():
    studies={s:audit(ROOT/"evidence"/(s+".json.gz")) for s in ("optimal","retrospective")}
    holdout=studies["optimal"]["rows"]
    central=[r["se_reduction"] for r in holdout if r["k"]==8]
    rare=[r["se_reduction"] for r in holdout if r["rare"]]
    criteria=dict(central_passes=sum(x>=.05 for x in central),central_count=len(central),
                  rare_passes=sum(x<.01 for x in rare),rare_count=len(rare))
    return dict(criteria=criteria,studies=studies)


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
