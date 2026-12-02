"""Deterministically choose three voicings at each landing, then search every ticket sequence."""
import itertools
import json
import random
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
CHORDS = {"C": (0,4,7), "Am": (9,0,4), "F": (5,9,0), "Dm": (2,5,9), "Gm": (7,10,2), "G": (7,11,2), "Em": (4,7,11), "A": (9,1,4), "B": (11,3,6), "B♭": (10,2,5)}
# name, key, chord sequence, starting voicing, required held voices per stop, limits
SPECS = [
    ("Stillwater", "C major", "C Am F C", [48,55,64], [1,1,1], 6),
    ("Lantern Reach", "F major", "F Dm Gm C F", [48,57,65], [1,1,1,1], 6),
    ("Tern Narrows", "E minor", "Em G Am B Em", [52,59,67], [2,0,0,1], 5),
    ("Bellmouth", "D minor", "Dm B♭ Gm A Dm", [50,57,65], [2,1,0,1], 7),
    ("The Long Crossing", "C major", "C Em Am F Dm G C", [48,55,64], [1,1,2,1,1,1], 7),
]
def pool(symbol):
    return [p for p in itertools.product(range(40,61),range(50,71),range(57,80))
            if p[0]<p[1]<p[2] and p[1]-p[0]<=16 and p[2]-p[1]<=16 and set(n%12 for n in p)==set(CHORDS[symbol])]
def travel(a,b):
    return [abs(x-y) for x,y in zip(a,b)]
def legal(a,b,h,cap):
    d=travel(a,b)
    return max(d)<=cap and d.count(0)>=h
def build(spec,seed):
    name,key,symbols,start,holds,cap=spec
    names=symbols.split()
    rng=random.Random(seed)
    pools=[pool(n) for n in names[1:]]
    for attempt in range(16000):
        paths=[([],tuple(start),0)]
        stops=[]
        for i,options in enumerate(pools):
            parents=set(p[1] for p in paths)
            ranked=sorted(options,key=lambda new: min(sum(travel(old,new)) for old in parents)+rng.uniform(0,11))
            acceptable=[new for new in ranked if any(legal(old,new,holds[i],cap) for old in parents)]
            if not acceptable: break
            choices=acceptable[:rng.choice([2,3])]
            choices.extend(new for new in ranked if new not in choices)
            choices=choices[:3]
            rng.shuffle(choices)
            paths=[(history+[j],new,cost+sum(travel(old,new))) for history,old,cost in paths for j,new in enumerate(choices) if legal(old,new,holds[i],cap)]
            stops.append(dict(chord=names[i+1],hold=holds[i],options=choices))
        if len(stops)!=len(pools) or len(paths)<2: continue
        costs=sorted(set(p[2] for p in paths))
        if len(costs)<2: continue
        budget=costs[min(1,len(costs)-1)]
        if seed>0 and len(costs)>1 and any(p[2]>budget for p in paths) is False and attempt<1200:continue
        return dict(name=name,key=key,home=names[0],start=start,cap=cap,budget=budget,stops=stops)
    raise RuntimeError(name)
if __name__=="__main__":
    routes=[build(spec,i) for i,spec in enumerate(SPECS)]
    (BASE/"routes.js").write_text("globalThis.FERRY_ROUTES = "+json.dumps(routes,indent=2,ensure_ascii=False)+";\n")
