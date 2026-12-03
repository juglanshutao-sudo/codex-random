import itertools,json,subprocess,sys
from fractions import Fraction as F
from math import comb
n=7
rho,q,a=F(2,3),F(2,7),F(3,8)
mass=(1-rho,rho*q,rho*(1-q))
out=json.loads(subprocess.check_output([sys.executable,"mcnemar.py","mixture",str(n),"--rho",str(rho),"--q",str(q),"--alpha",str(a)]))
rates=[F(0),F(0)]
total=F(0)
for sequence in itertools.product(range(3), repeat=n):
    b,c=sequence.count(1),sequence.count(2)
    d=b+c
    p=mass[0]**(n-d)*mass[1]**b*mass[2]**c
    total+=p
    weights=[comb(d,i) for i in range(d+1)]
    strict=sum(w for w in weights if w<weights[b])
    tied=sum(w for w in weights if w==weights[b])
    vals=(F(strict+tied,2**d), F(1) if b==c else F(2*strict+tied,2**(d+1)))
    for i in range(2):
        if vals[i]<=a: rates[i]+=p
assert total==1 and rates==[F(out[m]["mixture_fraction"]) for m in ("exact","mid")]
print("2187 ordered histories: exact =",rates[0],"mid =",rates[1])
for row in subprocess.check_output([sys.executable,"mcnemar.py","mixture","128","--rho","0","1","--q","1/2","1"]).splitlines():
    x=json.loads(row)
    if x["rho"]=="0": assert all(x[m]["mixture_fraction"]=="0" for m in ("exact","mid"))
    else: assert all(x[m]["mixture_fraction"]==x[m]["fixed_d_equals_n_fraction"] for m in ("exact","mid"))
print("N=128 endpoint controls (rho=0/1, q=.5/1) passed")
