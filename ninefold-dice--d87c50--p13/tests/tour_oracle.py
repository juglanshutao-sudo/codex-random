"""Rational-valued reference, using histograms and conditional suffix sets."""
import json
import math
import sys
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data = json.loads(Path(sys.argv[1] if len(sys.argv)>1 else root/"evidence/v3/strategy.json").read_text())
faces = [(2,2,3,10,10,10),(1,1,9,9,9,12),(5,5,6,8,8,8),(4,4,7,7,7,11)]
def duel(a,b):
    return F(int(a>b)) + F(a==b,2)

@lru_cache(None)
def capture(die, rival_face):
    return sum(duel(x,rival_face) for x in faces[die])/6

@lru_cache(None)
def plans(table, order):
    options=[]
    for i in range(4):
        if table==0:
            options.extend((i,(i+b)%4,(i+b+1)%4) for b in (1,2))
        elif table==1:
            options.extend((i,(i+2)%4,(i+b)%4) for b in (1,3))
        else:
            selected=[i]
            for opponent in order[:2]:
                def rank(die):
                    return (sum(capture(die,b) for b in faces[opponent]), -die)
                selected.append(max(set(range(4))-set(selected),key=rank))
            options.append(tuple(selected))
    return tuple(options)

def calculate(p):
    order=tuple(p["order"])
    @lru_cache(None)
    def forecast(table, wins, tables, tokens, paths):
        if not paths[0]:
            total_tables=tables+int(wins>=2)
            if table==2:
                return F(total_tables>=2)
            return forecast(table+1,0,total_tables,tokens,plans(table+1,order))
        die=order[3-len(paths[0])]
        rivals=Counter(path[0] for path in paths)
        expected=0
        for rival,frequency in rivals.items():
            tails=tuple(path[1:] for path in paths if path[0]==rival)
            outcomes=Counter(product(faces[die],faces[rival]))
            branches={}
            for spend in range(min(tokens,1)+1):
                branches[spend]=[forecast(table,wins+result,tables,tokens-spend,tails) for result in (0,1)]
            for (a,b),n in outcomes.items():
                choices=[]
                for spend,(loss,win) in branches.items():
                    prob=capture(die,b) if spend else duel(a,b)
                    choices.append(loss+(win-loss)*prob)
                expected+=F(n*frequency,36*len(paths))*max(choices)
        return expected

    known=tuple(p["seen"])
    paths=tuple(path[len(known):] for path in plans(p["table"],order) if path[:len(known)]==known)
    out={}
    for spend in range(min(p["tokens"],1)+1):
        loss,win=(forecast(p["table"],p["won"]+v,p["tables"],p["tokens"]-spend,paths) for v in (0,1))
        outcome=capture(order[len(known)-1],p["foe"]) if spend else duel(p["you"],p["foe"])
        out["redraw" if spend else "keep"]=loss+(win-loss)*outcome
    return out

checked={}
for key,case in data["examples"].items():
    exact=calculate(case["position"])
    for action,val in exact.items():
        assert math.isclose(float(val),case["model"][action],abs_tol=1e-12,rel_tol=0)
    if "redraw" not in exact:
        assert case["model"]["redraw"] is None
    checked[key]={k:str(v) for k,v in exact.items()}
print(json.dumps({"method":"Fraction recursion over outcome histograms and surviving opponent route suffixes","cases":checked},indent=2))
