"""Exact Markov path risks from integer transition weights and independent masks."""
import csv,itertools,math,sys
from functools import cache
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from dependence import stress
@cache
def masks(n,p,alpha):
    masses=[math.comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)]
    out=[]
    for s in range(n+1):
        f=n-s; 
        # Form the integrated path probability as the product of predictive draws.
        m=F(1)
        for j in range(n):
            same=j if j<s else j-s
            m*=F(2*same+1,2*j+2)
        out.append((min(sum(masses[:s+1]),sum(masses[s:]))<alpha/2, alpha*m>p**s*(1-p)**f))
    return out
def risk(p,rho,sched):
    q0=p*(1-rho);q1=q0+rho
    d=math.lcm(q0.denominator,q1.denominator)
    qs=(int(q0*d),int(q1*d)); N=max(sched); result=[]
    for method in (0,1):
        alive={(0,0):p.denominator-p.numerator,(1,1):p.numerator}
        for n in range(1,N+1):
            if n in sched:
                flags=masks(n,p,F(1,20))
                alive={k:v for k,v in alive.items() if not flags[k[1]][method]}
            if n==N: break
            nxt={}
            for (last,s),v in alive.items():
                for bit,q in enumerate((d-qs[last],qs[last])):
                    k=bit,s+bit
                    nxt[k]=nxt.get(k,0)+q*v
            alive=nxt
        result.append(1-F(sum(alive.values()),p.denominator*d**(N-1)))
    return result
mx=0
for r in csv.DictReader(open('evidence/dependence.csv')):
    p=F(r['p']);rho=F(r['rho'])
    vals=risk(p,rho,set(range(10,101)))
    err=max(abs(float(v)-float(r[k])) for v,k in zip(vals,('cp_ever','mixture_ever')))
    mx=max(err,mx)
    print("rho",str(rho),*[round(float(v),12) for v in vals])
assert mx<1e-13
for p,rho in [(F(1,2),-1),(F(1,4),F(-1,3)),(F(1,5),F(3,4)),(F(9,10),F(1)),(F(1,8),0)]:
    looks=[1,3,7,12,15]; want=risk(p,rho,set(looks))
    got=stress(float(p),float(rho),.05,looks)
    assert all(abs(float(v)-got[k])<2e-14 for v,k in zip(want,('cp_ever','mixture_ever')))
print("max frozen difference",mx,"5 additional path-law/schedule controls passed")
