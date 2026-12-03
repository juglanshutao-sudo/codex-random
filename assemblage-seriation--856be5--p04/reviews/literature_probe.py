"""Independent V1 audit by /root/review_literature. Run at the project root."""
import csv
import json
from itertools import permutations
from statistics import mean

rows=[json.loads(s) for s in open("evidence/v1/study/trials.jsonl")]
def folded(order,truth):
    positions={v:i for i,v in enumerate(truth)}
    errors=sum(positions[a]>positions[b] for i,a in enumerate(order) for b in order[i+1:])
    return min(errors,len(order)*(len(order)-1)//2-errors)
for r in rows:
    d=folded(r["representative"],r["truth"])-folded(r["baseline"],r["truth"])
    assert d==r["delta"]
def gaps(order,mapping,types):
    total=0
    for bit in range(types):
        present=[i for i,s in enumerate(order) if mapping[s] & (1<<bit)]
        if present:
            total+=present[-1]-present[0]+1-len(present)
    return total
wins=[r for r in rows if r["delta"]>0]
for w in (wins[0], next(r for r in wins if r["fn"] or r["fp"])):
    inp=dict(w["input"])
    scored=[(gaps(seq,inp,w["types"]),seq) for seq in permutations(sorted(inp)) if seq<seq[::-1]]
    best=min(g for g,_ in scored)
    bestset=[s for g,s in scored if g==best]
    print("first witness",w["width"],w["fn"],w["fp"],"seed",w["seed"],"minimum",best,"classes",len(bestset),"truth score",gaps(w["truth"],inp,w["types"]),"delivered distances",w["exact_distance"],w["greedy_distance"])
for width in ("short","long"):
    c=[r for r in rows if r["width"]==width and not(r["fn"] or r["fp"])]
    print("clean",width,mean(r["delta"] for r in c),sum(r["delta"]<0 for r in c),sum(r["delta"]==0 for r in c),sum(r["delta"]>0 for r in c))
real=list(csv.reader(open("examples/compiegne.csv")))
truth=json.load(open("examples/compiegne-truth.json"))
mp={row[0]:sum(int(c)<<j for j,c in enumerate(row[1:])) for row in real[1:]}
orders=[seq for seq in permutations(mp) if seq.index(truth[0])<seq.index(truth[-1]) and gaps(seq,mp,16)==0]
print("field example",len(orders),"truth optimal",tuple(truth) in orders)
