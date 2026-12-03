"""Independent enumeration of the whole one-level threshold family, including its record-only slice."""
from fractions import Fraction
from itertools import permutations
from math import factorial
from collections import Counter
for n,k in [(3,1),(4,2),(4,3),(5,2),(6,2),(7,3),(5,5)]:
    wins=Counter()
    for p in permutations(range(1,n+1)):
        ranks=[1+sum(y<x for y in p[:i]) for i,x in enumerate(p)]
        for s in range(n):
            for r in range(1,k+1):
                t=next((j for j in range(s,n-1) if ranks[j]<=r),n-1)
                wins[s,r]+=int(p[t]<=k)
    rec=max(w for (s,r),w in wins.items() if r==1)
    top=max(wins.values())
    print(n,k,Fraction(rec,factorial(n)),Fraction(top,factorial(n)),[a for a,b in sorted(wins.items()) if b==top][:10])
