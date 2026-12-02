"""Run in P02. SciPy binomial/beta functions, forward masks and external root solver."""
import csv
import math
import numpy as np
from scipy.special import betaln, xlogy, xlog1py
from scipy.stats import beta, binom
from scipy.optimize import brentq
err={}; primary={}
with open("evidence/conditions.csv") as f:
 for row in csv.DictReader(f):
    p=float(row["p"]); alpha=float(row["alpha"]); nmax=int(row["horizon"]); cadence=row['cadence']
    Ns={"final":{100},"tenth":set(range(10,101,10)),"all":set(range(10,101))}[cadence]
    live=[np.ones(1),np.ones(1)]; common=0; final=[]
    for n in range(1,nmax+1):
        live=[np.convolve(v,[1-p,p]) for v in live]
        if n not in Ns: continue
        k=np.arange(n+1)
        m=betaln(k+.5,n-k+.5)-betaln(.5,.5)
        cp=np.minimum(binom.cdf(k,n,p),binom.sf(k-1,n,p))<alpha/2
        mix=m-xlogy(k,p)-xlog1py(n-k,-p)>-math.log(alpha)
        common+=live[0][mix & (cp if n<nmax else np.ones(n+1,dtype=bool))].sum()
        for v,mask in zip(live,(cp,mix)):
            v[mask]=0
    for name,mask,v in zip(("cp","mixture"),(cp,mix),live):
        k=np.arange(n+1)
        terminal=binom.pmf(k,n,p)
        if name=="cp":
            lo=np.nan_to_num(beta.ppf(alpha/2,k,n-k+1),nan=0.0)
            hi=np.nan_to_num(beta.ppf(1-alpha/2,k+1,n-k),nan=1.0)
        else:
            def lower(s):
                if s==0: return 0.
                marg=betaln(s+.5,n-s+.5)-betaln(.5,.5)
                def eq(t): return marg+math.log(alpha)-xlogy(s,t)-xlog1py(n-s,-t)
                return brentq(eq,1e-15,s/n)
            lo=np.array([lower(s) for s in k]); hi=1-lo[::-1]
        for label,got in (("ever",1-v.sum()),("final_miss",terminal[mask].sum()),("final_mean_width",np.dot(terminal,hi-lo))):
            key=name+"_"+label; err[key]=max(err.get(key,0),abs(got-float(row[key])))
            if cadence=="all" and p==.5: primary[key]=float(got)
    err["mixture_miss_at_cp_stop"]=max(err.get("mixture_miss_at_cp_stop",0),abs(common-float(row["mixture_miss_at_cp_stop"])))
    if cadence=="all" and p==.5: primary["mixture_miss_at_cp_stop"]=float(common)
print("15 scenarios max absolute errors",{k:float(v) for k,v in err.items()})
print("primary",primary)
assert max(err.values())<5e-12
