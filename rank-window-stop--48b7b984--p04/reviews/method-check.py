"""Count exact stopping outcomes on the full relative-rank history tree, N<=8."""
import csv
import sys
from collections import defaultdict
from fractions import Fraction as F
from itertools import permutations
from math import factorial
from pathlib import Path

root=Path(sys.argv[1]).resolve()
with (root/'evidence/v1/paired.csv').open() as f:
    reported={(int(row['n']),int(row['k'])):row for row in csv.DictReader(f)}
for n in range(1,9):
    # Each observed prefix is a distinct information set including all past ranks.
    freq=defaultdict(lambda:[0]*(n+1))
    for deck in permutations(range(1,n+1)):
        h=()
        for t,card in enumerate(deck):
            h+=(1+sum(past<card for past in deck[:t]),)
            freq[h][card]+=1
    for k in range(1,n+1):
        stop={h:sum(counts[:k+1]) for h,counts in freq.items()}
        rankbounds={}
        def evaluate(skip=None,cap=None):
            # Values are counts in the original, equiprobable permutation space.
            values={}
            for h in sorted(freq,key=len,reverse=True):
                t=len(h)
                if t==n:
                    values[h]=stop[h]
                    continue
                wait=sum(values[h+(r,)] for r in range(1,t+2))
                if skip is None:
                    values[h]=max(stop[h],wait)
                else:
                    values[h]=stop[h] if t>skip and h[-1]<=cap else wait
            return F(values[(1,)],factorial(n))
        optimum=evaluate()
        for cap in range(1,n+1):
            # Fixed-cap baseline: all observation histories treated alike at each time.
            # Use symmetric counts summed over first-stop groups, independent of solve().
            total=[]
            for skip in range(n):
                survival=F(1)
                val=F(0)
                for t in range(skip+1,n):
                    cap_t=min(t,cap)
                    reward=sum(sum(freq[tuple([1]*(t-1)+[r])][:k+1]) for r in range(1,cap_t+1))
                    # Each rank history through t has n!/t! consistent full decks.
                    val+=survival*F(reward*factorial(t),factorial(n)*t)
                    survival*=F(t-cap_t,t)
                val+=survival*F(k,n)
                total.append(val)
            rankbounds[cap]=max(total)
            if n<=5: assert rankbounds[cap]==max(evaluate(s,cap) for s in range(n))
        record=rankbounds[1]
        assert record==F(reported[n,k]['record']) and optimum==F(reported[n,k]['optimal'])
        multi=max(rankbounds.values())
        if (n,k) in [(3,1),(4,2),(5,2),(6,3),(7,3),(8,4)]:
            print(f'N={n} k={k} record={record} best_constant_rankcap={multi} '
                  f'opt={optimum} opt_minus_bestcap={optimum-multi}')
    print(f'N={n} all {n} optimum and record rates matched; histories={len(freq)}')
