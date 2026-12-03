"""Check terminal probabilities, confidence endpoints, stopping inversion and matched cost."""
from collections import Counter
from fractions import Fraction as F
import csv, gzip, json, math
from itertools import product
from pathlib import Path
import sys
import numpy as np
from scipy import __version__ as scipy_version
from scipy.stats import beta, binom, nbinom
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frozen import cli, frozen, rows


def direct_terminal(cap,r,p):
    mass=Counter()
    for path in product(range(2),repeat=cap):
        wt = p**sum(path)*(1-p)**(cap-sum(path))
        k=0
        for t,x in enumerate(path,1):
            k+=x
            if k==r:
                mass[t,k,"hit"]+=wt
                break
        else:
            mass[t,k,"cap"]+=wt
    return mass


with frozen("P01") as src:
    print("numpy",np.__version__,"scipy",scipy_version)
    f=src/"data/states.csv.gz"
    with gzip.open(f,"rt") as stream:
        raw=list(csv.DictReader(stream))
    n=np.array([int(row["t"]) for row in raw])
    k=np.array([int(row["k"]) for row in raw])
    p=np.array([float(row["p"]) for row in raw])
    hit=np.array([r["reason"]=="hit" for r in raw])
    a,b=.025,.975
    low=np.where(k==0,0,beta.ppf(a,k,n-k+1))
    fixedhi=np.where(k==n,1,beta.ppf(b,k+1,n-k))
    stophi=np.where(hit & (k<n),beta.ppf(b,k,n-k),fixedhi)
    prob=np.where(hit,nbinom.pmf(n-k,np.maximum(1,k),p),binom.pmf(k,n,p))
    for name,x in (("mass",prob),("stop_lo",low),("fixed_cp_lo",low),("fixed_cp_hi",fixedhi),("stop_hi",stophi)):
        err=max(np.abs(np.array([float(row[name]) for row in raw])-x))
        print("registered all",len(raw),name,"largest |delta|",err)
        assert err<2e-12
    # Finite test of the complete terminal ordering, independent of root solving and endpoint formulae.
    cases=0
    for cap in (3,5,8):
        for threshold in range(1,cap+1):
            for prob in (F(1,8),F(1,2),F(7,8)):
                exact=direct_terminal(cap,threshold,prob)
                result=cli(src,"run.py","case","capped","--p",str(float(prob)),"--r",threshold,"--cap",cap,
                           "--confidence",.75,"--states")
                assert result.returncode==0,result.stderr
                data=json.loads(result.stdout)
                ratios={state:F(state[1],state[0]) for state in exact}
                for row in data["states"]:
                    key = row["t"],row["k"],row["reason"]
                    true_cover = all(sum(w for s,w in exact.items() if cmp(ratios[s],ratios[key]))>=F(1,8)
                                     for cmp in (lambda x,y:x<=y,lambda x,y:x>=y))
                    assert row["stop_covers"] == true_cover
                    assert repr(float(exact[key])) == repr(row["mass"])
                cases+=1
    print("direct path probability and inclusive-tail checks, including exact equality:",cases,"finite designs")
    table=rows(src/"data/summary.csv")
    for r in table:
        if r["design"]=="capped" and r["p"]=="0.5" and r["r"]=="3" and r["cap"]=="12":
            mean=float(r["mean_trials"])
            L=math.floor(mean)
            frac=mean-L
            risk=.25*((1-frac)/L+frac/(L+1))
            print("p=.5 r=3 C=12 E[N]=",mean,"mix fixed independent N=5 or 6 P(N=6)=",frac,
                  "matched cost MSE",risk,"capped raw",r["mse_proportion"],"capped conditional",r["mse_conditional"])
    extreme=cli(src,"run.py","case","inverse","--r",3,"--limit",3,"--p","1e-310")
    print("accepted mathematical p=1e-310 inverse r=L=3 output:",extreme.returncode,extreme.stderr.strip())
    assert extreme.returncode==2 and "JSON" in extreme.stderr
    print("analytic mean=3e310, positive finite real outside float64 range; null state and wide tail bounds still representable")
