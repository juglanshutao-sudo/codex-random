"""V0 exhaustive unordered triples and directly compared face pairs."""
from collections import Counter
from itertools import combinations, combinations_with_replacement, product
import json

def census(d, cap, budget, distinct):
    choose = combinations if distinct else combinations_with_replacement
    dice = [faces for faces in choose(range(1, cap+1), d) if sum(faces)==budget]
    margins = [[0]*len(dice) for _ in dice]
    for i, j in combinations(range(len(dice)), 2):
        wins = losses = 0
        for x, y in product(dice[i], dice[j]):
            wins += x > y
            losses += x < y
        margins[i][j] = wins-losses
        margins[j][i] = losses-wins
    hist = Counter()
    for i, j, k in combinations(range(len(dice)), 3):
        edges = margins[i][j], margins[j][k], margins[k][i]
        if min(edges)>0:
            hist[min(edges)] += 1
        elif max(edges)<0:
            hist[-max(edges)] += 1
    center = [i for i,die in enumerate(dice) if all(x+y==cap+1 for x,y in zip(die,reversed(die)))]
    return dict(d=d,M=cap,S=budget,distinct=distinct,dice=len(dice),cycle_hist=dict(sorted(hist.items())),cycles=hist.total(),max_margin=max(hist,default=0),mirror_pairs=sum(1 for _ in combinations(center,2)),mirror_nonzero=sum(margins[i][j]!=0 for i,j in combinations(center,2)))

if __name__ == '__main__':
    print(json.dumps([census(d,m,d*(m+1)//2,v) for d,m,v in product((4,5,6),(6,8,10),(False,True))],indent=2))
