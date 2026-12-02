"""Independent tuple-state posterior over indistinguishable ordinal histories."""
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import permutations, product
from math import factorial, prod
from hashlib import sha256
from pathlib import Path
from adaptive import frontier

@lru_cache(None)
def completions(left):
    return factorial(sum(left)) // prod(factorial(x) for x in left)

def conditional(counts, skip):
    def visit(states, depth):
        branches=defaultdict(lambda: [defaultdict(int), 0])
        for left, multiplicity in states.items():
            record=max((j for j,n in enumerate(left) if n<counts[j]),default=-1)
            for j,n in enumerate(left):
                if n==0: continue
                updated=left[:j]+(n-1,)+left[j+1:]
                group=branches[(j>record)-(j<record)]
                group[0][updated]+=multiplicity
                if j==len(left)-1: group[1]+=multiplicity*completions(updated)
        total=0
        for state, stop in branches.values():
            defer=visit(state,depth+1)
            total+=max(stop,defer) if depth>=skip else defer
        return total
    return Fraction(visit({counts:1},0),completions(counts))

# Enumerate deterministic stopping decisions on every preterminal public history for N<=4.
def exhaustive(counts,skip):
    seqs=set(permutations([j for j,c in enumerate(counts) for _ in range(c)]))
    traces=[]
    for seq in seqs:
        trace=[]
        best=-1
        for rank in seq:
            trace.append((rank>best)-(rank<best))
            best=max(rank,best)
        traces.append((seq,trace))
    histories=sorted({tuple(t[:i+1]) for _,t in traces for i in range(skip,len(t)-1)})
    scores=[]
    for bits in product((False,True),repeat=len(histories)):
        take={h for h,b in zip(histories,bits) if b}
        wins=0
        for seq,t in traces:
            index=next((i for i in range(skip,len(seq)-1) if tuple(t[:i+1]) in take),len(seq)-1)
            wins+=seq[index]==len(counts)-1
        scores.append(wins)
    return Fraction(max(scores),len(seqs))

print('adaptive.py sha256',sha256(Path('adaptive.py').read_bytes()).hexdigest(),flush=True)
pairs=0
for counts in [(4,),(1,1,1,1),(1,2,1),(1,1,2),(2,2),(1,)]:
    for skip in range(sum(counts)):
        assert exhaustive(counts,skip)==conditional(counts,skip)==Fraction(frontier(counts,skip)['success_fraction'])
        pairs+=1
print('exhaustive public-history policies',pairs,'matched',flush=True)
for c in [(3,3,3,3),(6,3,2,1),(1,2,3,6)]:
    expected=conditional(c,4)
    assert Fraction(frontier(c,4)['success_fraction'])==expected
    print(c,'frontier',expected,flush=True)
for skip in (True, 0.5):
    try:
        value=frontier((1,2),skip)
        print('unexpectedly accepted skip=',skip, value['success_fraction'])
    except ValueError:
        print('rejected',skip)
