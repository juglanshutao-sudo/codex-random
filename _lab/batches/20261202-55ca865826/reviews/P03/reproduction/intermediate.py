"""Convolve batch-level count polynomials to check the 24 intermediate pooled cells."""
import csv
import json
import math
from pathlib import Path
import sys
from statistics import NormalDist

import numpy as np

root = Path(sys.argv[1])
rows=[]
with (root/"evidence/study/rates.csv").open() as fh:
    for r in csv.DictReader(fh):
        rho=float(r["rho"]); m=int(r["repeats"]); b=int(r["batches"])
        if m<=1 or rho!=.5 or not r["method"].startswith("pooled"):
            continue
        h=float(r["grid"]); method=r["method"].split("_")[1]; margin=r["margin"]
        q={"uniform":.95,"lognormal":math.exp(.8*NormalDist().inv_cdf(.95)),
           "bimodal":3-math.sqrt(.125)}[margin]
        threshold = q if method=="raw" else (math.floor(q/h)+int(method=="floor"))*h
        def triangle(x):
            if x<=0: return 0.
            if x>=1: return 1.
            return 2*x*x if x<=.5 else 1-2*(1-x)**2
        if margin=="uniform": u=min(1.,max(threshold,0.))
        elif margin=="lognormal": u=NormalDist().cdf(math.log(threshold)/.8)
        else: u=.8*triangle(threshold)+.2*triangle(threshold-2)
        # Distribution of count of sub-threshold observations within a batch.
        one=[(1-rho)*math.comb(m,j)*u**j*(1-u)**(m-j) for j in range(m+1)]
        one[0]+=rho*(1-u); one[m]+=rho*u
        poly=np.array([1.])
        for _ in range(b): poly=np.convolve(poly,one)
        exact=float(poly[:int(r["pooled_rank"])].sum())
        mcse=math.sqrt(max(0.,exact*(1-exact))/int(r["trials"]))
        rows.append(dict(cell=r["cell"],margin=margin,method=method,expected=exact,
                         published=float(r["rate"]),standardized_error=(float(r["rate"])-exact)/mcse if mcse else None))
print(json.dumps(rows,indent=2))
