"""Run from any directory: python challenge.py /path/to/frozen/archive/root"""

from collections import Counter
import csv
from fractions import Fraction as F
import gzip
from itertools import product
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.special import betaln, ndtri
from scipy.stats import beta

root = Path(sys.argv[1]).resolve()


def project(slot):
    return next(root.glob("*--fd6--p" + slot))


def p01():
    keys = "a1 a2 b1 b2".split()
    tally = Counter()
    with (project("01") / "data/trials.csv").open() as f:
        for row in csv.DictReader(f):
            orig = {k: F(int(row[k]), 4) for k in keys}
            w = F(int(row["weight1_quarters"]), 4)
            def contrast(v):
                return w*(v["a1"]-v["b1"]) + (1-w)*(v["a2"]-v["b2"])
            # Enumerate all five completions in the published population.
            values = [contrast({**orig, row["mask"]: F(j, 4)}) for j in range(5)]
            assert [min(values), max(values), contrast(orig)] == [F(row[k]) for k in ("lower","upper","truth")]
            truth = "positive" if contrast(orig) > 0 else "negative" if contrast(orig) < 0 else "zero"
            call = row["bounds_call"]
            assert call == truth or call == "abstain"
            tally[call]+=1
    from io import StringIO
    sys.path.insert(0, str(project("01")))
    from rates import load_table, audit
    hdr = "stratum,weight,a_events,a_total,b_events,b_total\n"
    rows = ["late,11/17,0,0,1,3","early,6/17,2,7,0,0", "unused,0,0,0,0,0"]
    got = audit(load_table(StringIO(hdr+"\n".join(rows))))
    swapped = ["late,22/17,1,3,0,0","early,12/17,0,0,2,7","unused,0,0,0,0,0"]
    rev = audit(load_table(StringIO(hdr+"\n".join(reversed(swapped)))))
    lo,hi = (got["standardized"][k] for k in ("lower","upper"))
    assert [lo, hi] == [-rev["standardized"]["upper"],-rev["standardized"]["lower"]]
    assert [lo,hi] == [F(-167,357),F(190,357)]
    print("P01 census", tally, "case+swapped", lo, hi)


def p02():
    sys.path.insert(0, str(project("02")))
    from ledger import evaluate, interval
    # A schedule, parameter and level absent from the released oracle.
    p,alpha,looks = .37,.08,[2,5,7,11]
    cached = {}
    max_width_diff=0.
    for n in looks:
        for s in range(n+1):
            lo = 0. if s==0 else beta.ppf(alpha/2,s,n-s+1)
            hi = 1. if s==n else beta.ppf(1-alpha/2,s+1,n-s)
            x,y = interval("cp",n,s,alpha)
            max_width_diff = max(max_width_diff, abs(x-lo),abs(y-hi))
            mlog = betaln(s+.5,n-s+.5)-betaln(.5,.5)
            cached[n,s]=(not lo<=p<=hi, math.log(alpha)+mlog>s*math.log(p)+(n-s)*math.log1p(-p))
    counts = [0.,0.,0.]
    for path in product([0,1],repeat=11):
        idx = [cached[n,sum(path[:n])] for n in looks]
        first_cp = next((j for j,(cp,_) in enumerate(idx) if cp),len(looks)-1)
        flags = [any(t[0] for t in idx),any(t[1] for t in idx),idx[first_cp][1]]
        w=p**sum(path)*(1-p)**(len(path)-sum(path))
        for j, flag in enumerate(flags):
            if flag: counts[j]+=w
    res,_ = evaluate(p,alpha,looks)
    observed=[res[k] for k in ["cp_ever","mixture_ever","mixture_miss_at_cp_stop"]]
    error=max(abs(x-y) for x,y in zip(counts,observed))
    assert error < 1e-13 and max_width_diff < 1e-13
    print("P02 independent ordered paths", 2**11, counts, "max differences", error, max_width_diff)


def p03():
    import json
    from scipy.special import lambertw
    sys.path.insert(0, str(project("03")))
    from counter import roots
    ys = np.geomspace(1e-120, .367, 512)
    err=0.
    for y in ys:
        for val,branch in zip(roots(y),[0,-1]):
            oracle=-lambertw(-y,branch).real
            err=max(err,abs(val-oracle)/oracle)
    assert err<1e-12
    result=subprocess.run([sys.executable,"eclipse.py","infer","--open-count","2","--open-time","6",
                           "--filtered-count","7","--filtered-time","60","--nominal",".35"],
                          cwd=project("03"),capture_output=True,text=True,check=True)
    model=json.loads(result.stdout)["dual"]
    assert F(7,60) == F(7,20)*F(2,6)
    counts=Counter()
    with gzip.open(project("03")/"results/trials.csv.gz","rt") as f:
        for r in csv.DictReader(f):
            n_open,n_fil=int(r["open_part"]),int(r["filtered_part"])
            q=F(r["open_fraction"]); a=F(r["nominal"])
            if n_open and n_fil:
                sign=n_fil*q-a*n_open*(1-q)
                if sign==0: counts["exact_positive_count_ties"]+=1
                expected="ok" if sign>0 else "nonpositive"
                counts["status_matches"]+=int(expected==r["dual_status"])
                counts["positive_both"]+=1
    print("P03 max relative root error",err,"archived",counts,"equality case",model)


def p04():
    sys.path.insert(0, str(project("04")))
    from inference import endpoints, rounded
    from oracle import population
    # Deterministic equally weighted midpoint quadrature in Gaussian CDF coordinates.
    count=400_000
    noise=ndtri((np.arange(count)+.5)/count)
    max_error=0.
    for r,h,phase,bias,sd in [(.73,0,0,.17,1.2),(9.,.33,.37,-.2,.78),(2.,4,.5,0,1)]:
        obs=r+bias+sd*noise
        data=rounded(obs,r,h,phase) if h else obs
        for method in ("inverse","expanded","delta"):
            lo,hi=endpoints(data,1.,1.,method,h)
            numerical=float(np.mean((lo<=1/r)&(1/r<=hi)))
            pred=population(r,bias,sd,h,phase,method)["hit"]
            max_error=max(max_error,abs(pred-numerical))
            print("P04",r,h,phase,method,"quadrature",numerical,"formula",pred)
    assert max_error < 6/count
    print("P04 max quadrature error",max_error)

if __name__=="__main__":
    for case in (p01,p02,p03,p04):
        case()
