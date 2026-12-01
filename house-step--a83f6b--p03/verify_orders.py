"""Independently audit the six-order follow-up using exact quota optimization."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
from itertools import combinations_with_replacement, permutations, product
import json
from pathlib import Path

ORDERS = list(permutations(range(3)))
NAMES = ["".join("ABC"[i] for i in p) for p in ORDERS]


def optimal_states(weights, h):
    total = sum(weights)
    num = [w*h for w in weights]
    floors = [n//total for n in num]
    candidates = []
    for bonus in product((0,1), repeat=3):
        seats = tuple(x+y for x,y in zip(floors,bonus))
        if sum(seats) == h:
            err = sum((s*total-n)**2 for s,n in zip(seats,num))
            candidates.append((err,seats))
    best = min(x for x,_ in candidates)
    options = [seats for cost,seats in candidates if cost==best]
    if len(options)==1:
        tie = "strict" if len({n%total for n in num})==3 else "other"
        return [options[0]]*6, tie
    return [max(options, key=lambda s: tuple(s[i] for i in order)) for order in ORDERS], "cutoff"


def verify(directory):
    summary = json.loads((directory/"summary.json").read_text())
    examples = json.loads((directory/"examples.json").read_text())
    counts, totals, classes = Counter(), Counter(), Counter()
    strata = defaultdict(Counter)
    first = {}
    inputs = sorted((w for w in combinations_with_replacement(range(1,49),3)
                     if 8<=sum(w)<=50), key=lambda w:(sum(w),w))
    with gzip.open(directory/"orders.csv.gz","rt") as stream:
        reader = csv.reader(stream)
        assert next(reader)==["a","b","c","h","tie",*NAMES], "column names"
        for w in inputs:
            before, old_tie = optimal_states(w,3)
            for h in range(3,31):
                after, new_tie = optimal_states(w,h+1)
                flags = ["".join("ABC"[i] for i in range(3) if a[i]<b[i])
                         for b,a in zip(before,after)]
                ties = {old_tie,new_tie}
                tie = "cutoff" if "cutoff" in ties else ("other" if "other" in ties else "strict")
                row = next(reader)
                assert row == [*map(str,w),str(h),tie,*flags], (w,h)
                n = sum(map(bool,flags))
                counts[n] += 1
                strata[tie][n] += 1
                totals.update(name for name,f in zip(NAMES,flags) if f)
                if n==0:
                    label="never"
                elif n==6:
                    label="always_"+tie
                else:
                    label="depends_ABC_loses" if flags[0] else "depends_ABC_keeps"
                classes[label] += 1
                if n and label not in first:
                    first[label] = dict(weights=list(w), h=h, orders={
                        name:dict(before=list(b),after=list(a),losers=flag)
                        for name,b,a,flag in zip(NAMES,before,after,flags)})
                before, old_tie = after, new_tie
        assert next(reader,None) is None, "extra rows"
    def bins(counter):
        return {str(i):counter[i] for i in range(7)}
    expected = dict(transitions=sum(counts.values()),per_order=dict(totals),
                    orders_with_loss=bins(counts),
                    tie_by_orders_with_loss={key:bins(c) for key,c in strata.items()},
                    ABC_sensitivity=dict(classes))
    assert summary == expected, "summary"
    assert examples == first, "minimum case or detailed counterfactual"
    print(f"Verified {sum(counts.values())} rows, {6*sum(counts.values())} fixed-order outcomes, "
          f"{len(first)} minimal examples, all histograms and identity-preserving seat allocations.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable verification")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    verify(parser.parse_args().directory)
