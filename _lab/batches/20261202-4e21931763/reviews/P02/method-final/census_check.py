"""Solve three encoders by exhaustive successor lists and rational conditional expectation."""
from fractions import Fraction
from functools import cache
from itertools import product
import json
from pathlib import Path
import sys


def means(labels, q):
    @cache
    def value(s):
        totals = [Fraction() for _ in range(3)]
        options = [m for m in range(q) if m!=labels[s]]
        for m in options:
            children = [t for t in range(len(labels)) if labels[t]==m and t&s==s]
            if not children:
                continue
            minimum = min((s^t).bit_count() for t in children)
            tight = [t for t in children if (t^s).bit_count()==minimum]
            reward = [value(min(tight))[0], max(value(t)[1] for t in tight),max(value(t)[2] for t in children)]
            for i, r in enumerate(reward):
                totals[i]+=1+r
        return tuple(v/len(options) for v in totals)
    return value(0)


root = Path(sys.argv[1])
for allow_null, q in [(False,3),(True,3),(True,2)]:
    symbols = list(range(q)) + ([None] if allow_null else [])
    count = ties = extra = 0
    for tail in product(symbols,repeat=7):
        labels = (0,) + tail
        if set(range(q))-set(labels):
            continue
        count+=1
        a,b,c=means(labels,q)
        assert a<=b<=c
        ties+=a<b
        extra+=b<c
    print('three cells, symbols',q,'null allowed',allow_null,'tables, tie gain, extra gain', count,ties,extra)
    if not allow_null:
        result = json.loads((root/'evidence/three-cell-census.json').read_text())
        assert [count,ties,extra]==[result[k] for k in ['surjective','tables_with_tie_gain','tables_with_extra_flip_gain']]
    assert extra==0
for name in ['tie3','extra4']:
    book = json.loads((root/'examples'/f'{name}.json').read_text())
    a,b,c=means(book['decode'],book['symbols'])
    stored=next(r for r in json.loads((root/'evidence/diagnosis.json').read_text()) if r['book']==book['name'])
    assert [a,b,c]==[Fraction(stored[k]) for k in ['greedy_mean','best_minflip_mean','unrestricted_mean']]
    print(book['name'], 'exact expected changes', a,b,c)
