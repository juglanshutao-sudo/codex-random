"""Run from the checkout, passing its directory as the first argument; no source writes."""
from fractions import Fraction as F
from collections import Counter
from itertools import accumulate
import math, sys, json
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import relay
rates = F(1,50), F(1,20), F(1,10)
rhos = F(0), F(2,5), F(3,4), F(9,10)
def oracle(n, cap, p, r):
    # Independent exact Bellman-Ford on the directed interval graph, fixed rational input.
    zero = 1-p
    vals = [0,1]
    for length in range(2,cap+1):
        zero *= 1-(1-r)*p
        vals.append(1+length*(1-zero))
    distances = [None]*(n+1); distances[0] = 0
    for a in range(n):
        for k in range(1,min(cap,n-a)+1):
            new = distances[a]+vals[k]
            if distances[a+k] is None or distances[a+k] > new:
                distances[a+k] = new
    return distances[-1],vals

def periodic_cost(plan,p,r,gap_mode):
    # Independent generative contrast. Uniform rotation of a finite cycle is stationary.
    transitions=p*(1-p)*(1-r)
    L=math.lcm(transitions.denominator,p.denominator)
    patterns=int(L*transitions); pos=int(p*L); neg=L-pos
    def buckets(total):
        return [total//patterns+int(i<total%patterns) for i in range(patterns)]
    gaps=buckets(neg) if gap_mode=='uniform' else [neg-patterns+1]+[1]*(patterns-1)
    runs=buckets(pos)
    # An all-zero k-window has exactly (g-k+1)+ starting positions in a gap of size g.
    costs={k:1 if k==1 else 1+k*(1-F(sum(max(0,g-k+1) for g in gaps),L)) for k in set(plan)}
    assert sum(runs)/L==float(p) and F(patterns,L)==transitions
    return sum(costs[k] for k in plan)

for p in rates:
    for r in rhos:
        best,costs=oracle(193,32,p,r)
        plan=relay.plan_batch(193,32,float(p),float(r)); iid=relay.plan_batch(193,32,float(p),0)
        assert best==sum(costs[k] for k in plan)
        if r>=F(3,4):
            data={}
            for mode in ('uniform','concentrated'):
                a=periodic_cost(plan,p,r,mode); b=periodic_cost(iid,p,r,mode)
                data[mode]=round(100*float((b-a)/b),4)
            print(float(p),float(r),'Markov gain',round(100*(1-float(best/sum(costs[k] for k in iid))),4),'stationary periodic gain',data)
print('rational cost optima match all twelve registered conditions')
p=math.nextafter(.5,0.)
print('near tie',repr(p),'groups',relay.plan_batch(2,2,p,1),'exact advantage of [2]',2-(1+2*F.from_float(p)))
