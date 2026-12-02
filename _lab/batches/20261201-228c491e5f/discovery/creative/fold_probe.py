"""Check move diversity in small folds; disposable, intentionally not a game interface."""
import itertools
import functools
import json
import random
from collections import Counter
def sidefold(line,n,left):
    # Each tuple stores a pile's exposed (top, bottom). Only these surfaces can join.
    row=line if left else line[::-1]
    rest=list(row[n:])
    gained=0
    for i, (moving_top,moving_bottom) in enumerate(row[:n][::-1]):
        fixed_top, fixed_bottom=rest[i]
        if fixed_top==moving_top: gained+=fixed_top
        rest[i]=(moving_bottom,fixed_bottom)
    return tuple(rest if left else rest[::-1]),gained
def possible(line):
    for n in range(1,len(line)//2+1):
        for left in (True,False):
            state,score=sidefold(line,n,left)
            yield ('L' if left else 'R')+str(n),state,score
@functools.cache
def solve(line,player):
    if len(line)==1: return 0
    choices=[score+solve(state,-player) for _,state,score in possible(line)]
    return max(choices) if player==1 else min(choices)
rng=random.Random(47)
counts=Counter()
sample=None
for _ in range(100):
    row=tuple((rng.choice((-1,0,1)),rng.choice((-1,0,1))) for _ in range(8))
    vals={m:s+solve(st,-1) for m,st,s in possible(row)}
    counts['distinct opening values' if len(set(vals.values()))>1 else 'single value']+=1
    if min(vals.values())<0<max(vals.values()):
        counts['both win and loss via opening']+=1
        if sample is None: sample={'row_top_bottom':row,'optimal_response_margins':vals}
print(json.dumps({'seed':47,'eight_panel_deals':100,'outcomes':counts,'example':sample},indent=2))
