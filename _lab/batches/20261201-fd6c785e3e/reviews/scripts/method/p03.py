"""Run in P03. Compute exact ratio status, Lambert W roots, and paired contrasts from raw rows."""
import csv,gzip,json,math
from fractions import Fraction as F
from collections import Counter,defaultdict
from scipy.special import lambertw
import numpy as np
single_n=0; maxerr=0; ties=0; mismatches=[]; pri=Counter(); groups=defaultdict(list)
with gzip.open("results/trials.csv.gz","rt") as stream:
 for row in csv.DictReader(stream):
    T=F(row["duration"]); a=F(row["nominal"]); f=F(row["open_fraction"]); A=int(row["open_part"]); B=int(row["filtered_part"])
    x=float(row["x"]); at=T*f; bt=T-at
    estimates={}
    for key,trans in (("open",1),("filtered",a)):
        n=int(row[key+"_full"]); y=float(n/T)
        st="above_peak" if y>1/math.e else "zero_count" if n==0 else "ok"
        assert st==row[key+"_status"]
        if st=="ok":
            for branch,col in ((0,"_rate"),(-1,"_upper")):
                estimate=-lambertw(-y,branch).real/float(trans)
                maxerr=max(maxerr,abs(float(row[key+col])-estimate))
                if branch==0: estimates[key]=estimate
        single_n+=1
    if not (A and B):
        st="zero_both" if not (A or B) else "zero_open" if not A else "zero_filtered"
    else:
        ratio=(B/bt)/(a*A/at)
        ties+=int(ratio==1)
        st="ok" if ratio>1 else "nonpositive"
        if st=="ok":
            estimates["dual"]=math.log(float(ratio))/(1-float(a))
            maxerr=max(maxerr,abs(float(row["dual_rate"])-estimates["dual"]))
    if st!=row["dual_status"]:
        mismatches.append((row["group"],x,a,T,f,int(row["seed_index"]),A,B,st,row['dual_status']))
    if row["group"]=="primary":
        hits={m:int(m in estimates and np.sign(estimates[m]-1)==np.sign(x-1)) for m in ("open","dual","filtered")}
        pri.update(hits)
        groups[row["seed_index"]].append(hits)
print("raw rows",single_n//2,"single-arm comparisons",single_n,"max absolute rate error",float(maxerr),"positive-count ratio equalities",ties,"wrong statuses",len(mismatches))
print("first 10 wrong rows",mismatches[:10])
print("primary correct",pri,"seed blocks",len(groups))
for base in ("open","filtered"):
    ds=[sum(z["dual"]-z[base] for z in block)/2 for block in groups.values()]
    assert all(len(block)==2 for block in groups.values())
    print(base,Counter(ds),"contrast",np.mean(ds))
    # Only two different outcomes, one observed once: true conditional bootstrap count ~ Binomial(384,1/384).
    from scipy.stats import binom
    k=binom.ppf([.025,.975],len(ds),1/len(ds))
    common,rare=[v for v,n in Counter(ds).most_common()]
    print("exact percentile limits",sorted(common+(rare-common)*k/len(ds)))
print("frozen published pairs",json.load(open("results/paired.json")))
