"""Exact paired outcomes for four policies and reproducible counterfactual decks."""
import argparse
import json
from collections import Counter
from fractions import Fraction
from itertools import permutations, product
from math import factorial
from pathlib import Path
from audit import write
from stop import solve


def branch_audit(out):
    out.mkdir(parents=True,exist_ok=True)
    rows, paired, ties = [], [], []
    examples = {}
    for n in range(1,9):
        configs = []
        for k in range(1,n+1):
            p = solve(n,k)
            s = p.skips[0]
            skip, cap = p.best_levels[0]
            # Store only maps of permitted relative ranks. No model receives the deck.
            strict = {t:max((r for r in range(1,t+1) if p.accepts_if_wait_on_tie(t,r)),default=0)
                      for t in range(1,n+1)}
            configs.append((k,p,s,skip,cap,strict,Counter(),Counter()))
        for deck in permutations(range(1,n+1)):
            rs = [sorted(deck[:t]).index(deck[t-1])+1 for t in range(1,n+1)]
            for k,p,s,skip,cap,strict,counts,changes in configs:
                record = next((t for t in range(s,n-1) if rs[t]==1),n-1)
                level = next((t for t in range(skip,n-1) if rs[t]<=cap),n-1)
                take = next(t for t in range(n) if rs[t]<=p.cutoff[t+1])
                wait = next(t for t in range(n) if rs[t]<=strict[t+1])
                outcomes = tuple(int(deck[t]<=k) for t in (record,level,take,wait))
                counts[outcomes] += 1
                changes[take != wait] += 1
                purposes = []
                if (n,k) == (6,3) and outcomes[:3] in ((0,1,1),(0,0,1),(1,1,0)):
                    purposes.append('n6-k3-' + ''.join(map(str,outcomes[:3])))
                if (n,k) == (6,3) and not outcomes[1] and outcomes[2] and take == wait and take < level:
                    if p.rewards[take+1][rs[take]] > p.wait[take+1]:
                        purposes.append('n6-k3-strict')
                if (n,k) == (4,2) and outcomes[2] != outcomes[3]:
                    purposes.append('n4-k2-tie-' + ''.join(map(str,outcomes[2:])))
                for name in purposes:
                    if name not in examples:
                        examples[name] = {'k':k,'deck':deck}
        for k,p,s,skip,cap,strict,counts,changes in configs:
            total = factorial(n)
            assert sum(counts.values()) == total
            expected = [max(p.records),p.levels[skip,cap],p.optimal,p.optimal]
            for i,value in enumerate(expected):
                assert Fraction(sum(c for bits,c in counts.items() if bits[i]),total)==value
            for bits in product(range(2),repeat=4):
                rows.append((n,k,*bits,counts[bits]))
            for i,j,label in [(0,1,'record_single'),(1,2,'single_optimal'),(2,3,'tie_take_wait')]:
                cells = [sum(c for bits,c in counts.items() if (bits[i],bits[j])==pair)
                         for pair in product(range(2),repeat=2)]
                paired.append((n,k,label,*cells))
            ties.append((n,k,changes[True],changes[False],total))
    assert len(examples)==6
    write(out,'joint.csv','n k record single optimal_take optimal_wait count',rows)
    write(out,'paired.csv','n k left_right neither right_only left_only both',paired)
    write(out,'ties.csv','n k changed_pick same_pick total',ties)
    for name,d in examples.items():
        (out/(name+'.json')).write_text(json.dumps(d)+'\n')
    print(f'36 grids; {len(rows)} joint bins; {len(paired)} paired rows; {len(examples)} concrete counterexamples')
    print('both tie resolutions have optimal exact win rate in every cell')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    branch_audit(parser.parse_args().out)
