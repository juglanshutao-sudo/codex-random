"""Rescale a packing across the subset-sum precision cutoff, including a huge capacity."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from shelf import solve
# Verify optimum independently by explicit enumeration of sorted load multisets.
def optimum(cap, items):
    states = {()}
    for x in items:
        nxt = set()
        for state in states:
            nxt.add(tuple(sorted((*state,x))))
            for i,s in enumerate(state):
                if s+x <= cap:
                    nxt.add(tuple(sorted((*state[:i],s+x,*state[i+1:]))))
        states = nxt
    return min(map(len,states))

for cap in (4095,4096,4097,10**100):
    items = [cap * x // 10 for x in [2,2,2,2,2,5,7,7]]
    exact = optimum(cap,items)
    for budget in (0,1,4,10000):
        r = solve(cap,items,budget,'residual')
        classic = solve(cap,items,budget,'classic')
        assert r['lower'] <= exact <= r['upper'] and r['nodes'] <= budget
        if budget==10000:
            assert r['lower']==exact==r['upper']
        if cap>4096:
            assert all(classic[k]==r[k] for k in classic)
    print(f'capacity {cap}, exact {exact}, classic/residual nodes {classic["nodes"]}/{r["nodes"]}')
