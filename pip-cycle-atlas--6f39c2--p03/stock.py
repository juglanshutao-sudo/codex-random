"""Exhaustive complement test for a finite multiset of labelled faces."""
import argparse
from collections import defaultdict
from itertools import combinations, product
import json
from math import prod


def advantage(a, b):
    return sum(na * nb * ((i > j) - (i < j))
               for i, na in enumerate(a) for j, nb in enumerate(b))


def survey(stock, sides):
    if not stock or len(stock) > 12 or any(type(n) is not int or not 0 <= n <= 12 for n in stock):
        raise ValueError("provide 1..12 nonnegative inventory counts, at most 12 each")
    if not 0 < sides < sum(stock):
        raise ValueError("both die and complement must contain at least one face")
    if prod(n + 1 for n in stock) > 65000:
        raise ValueError("inventory exceeds exhaustive enumeration budget (65000 count vectors)")
    cells = defaultdict(list)
    for die in product(*(range(n + 1) for n in stock)):
        if sum(die) == sides:
            cells[sum(i*n for i,n in enumerate(die,1))].append(die)
    pairs = sum(len(f)*(len(f)-1)//2 for f in cells.values())
    if pairs > 100000:
        raise ValueError("inventory exceeds 100000 comparable pairs")
    changed = 0
    witness = None
    for budget, family in cells.items():
        complements = [tuple(n-x for n,x in zip(stock,d)) for d in family]
        for i,j in combinations(range(len(family)),2):
            before = advantage(family[i], family[j])
            after = advantage(complements[i], complements[j])
            if before != after:
                changed += 1
                if witness is None:
                    witness = dict(pip_budget=budget,a=family[i],b=family[j],
                                   complement_a=complements[i],complement_b=complements[j],
                                   before=before, after=after)
    return dict(stock=stock, sides=sides, budgets=len(cells), edges=pairs,
                changed_edges=changed, first_witness=witness)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sides',type=int)
    p.add_argument('stock',nargs='+',type=int)
    args = p.parse_args()
    try:
        print(json.dumps(survey(args.stock,args.sides),indent=2))
    except ValueError as err:
        p.exit(2,str(err)+'\n')
