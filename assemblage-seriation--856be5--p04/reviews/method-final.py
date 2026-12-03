"""Independent permutation scoring and dating comparison from observed matrices."""
import csv
from fractions import Fraction
from functools import lru_cache
from itertools import permutations, combinations
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np


@lru_cache
def indices(n):
    return np.array([p for p in permutations(range(n)) if p[0]<p[-1]])


def enumerate_orders(names, masks, columns):
    ids = indices(len(names))
    scores = np.zeros(len(ids),dtype=int)
    for j in range(columns):
        points = np.array([(m>>j)&1 for m in masks],dtype=bool)[ids]
        present = int(points[0].sum())
        if present >= 2:
            scores += len(names) - np.argmax(points,axis=1) - np.argmax(points[:,::-1],axis=1) - present
    return int(scores.min()), [tuple(names[k] for k in order) for order in ids[scores == scores.min()]]


def baseline(bits):
    def sim(a,b):
        union = bits[a]|bits[b]
        return Fraction((bits[a]&bits[b]).bit_count(),union.bit_count()) if union else Fraction(1)
    pairs = list(combinations(sorted(bits),2))
    chain=min(pairs,key=lambda ab:(-sim(*ab),ab))
    while len(chain)<len(bits):
        moves=[]
        for item in sorted(set(bits)-set(chain)):
            for new,old in [((item,)+chain,chain[0]),(chain+(item,),chain[-1])]:
                moves.append((-sim(item,old),min(new,new[::-1])))
        chain=min(moves)[1]
    return chain


def distance(s,truth):
    pos = {a:i for i,a in enumerate(truth)}
    d = sum(pos[a]>pos[b] for a,b in combinations(s,2))
    return min(d,len(s)*(len(s)-1)//2-d)


base = Path("evidence/v2/study")
rows=[json.loads(s) for s in (base/"trials.jsonl").read_text().splitlines()]
for row in rows:
    bits=dict(row["input"])
    names=sorted(bits)
    best,orders = enumerate_orders(names,[bits[k] for k in names],len(row["type_names"]))
    greedy=baseline(bits)
    assert (best,len(orders),list(orders[0]),list(greedy)) == (row["minimum_gaps"],row["classes"],row["representative"],row["baseline"])
    assert (distance(orders[0],row["truth"]),distance(greedy,row["truth"]))==(row["exact_distance"],row["greedy_distance"])
    assert row["delta"] == row["exact_distance"]-row["greedy_distance"]
print("complete raw comparison",len(rows),"matrices, 2,520 undirected representatives per matrix")
for folder,perturbed in [("counterexample",False),("perturbed-counterexample",True)]:
    first = next(r for r in rows if r["delta"]>0 and (not perturbed or r["fn"] or r["fp"]))
    saved = json.loads((base/folder/"scenario.json").read_text())
    assert all(first[k]==saved[k] for k in ["seed","width","fn","fp","intervals"])
    print(folder,first["seed"],first["exact_distance"],first["greedy_distance"])

matrix="examples/compiegne.csv"
table=list(csv.reader(open(matrix)))
names=sorted(r[0] for r in table[1:])
masks={r[0]:sum(int(x)<<j for j,x in enumerate(r[1:])) for r in table[1:]}
best,undirected=enumerate_orders(names,[masks[k] for k in names],len(table[0])-1)
known=[]
for iteration in range(8):
    args=[part for a,b in known for part in ("--before",a,b)]
    got=json.loads(subprocess.check_output([sys.executable,"next_pair.py",matrix,*args]))
    survivors=[s for axis in undirected for s in (axis,axis[::-1]) if all(s.index(a)<s.index(b) for a,b in known)]
    assert got["survivors"] == len(survivors) and got["minimum_gaps"]==best
    if len(survivors)==1:
        assert got["status"]=="unique" and got["best"] is None
        print("conditioned unique",known)
        break
    options=[]
    for a,b in combinations(names,2):
        ab=sum(s.index(a)<s.index(b) for s in survivors)
        ba=len(survivors)-ab
        if ab and ba:
            options.append((max(ab,ba),[a,b],ab,ba))
    expected=sorted(options)
    given=[(e["worst_remaining"],e["pair"],e["a_before_b"],e["b_before_a"]) for e in got["alternatives"]]
    assert expected==given and got["best"]==got["alternatives"][0]
    print("conditioned",known,"survivors",len(survivors),"best",given[0])
    known.append(("S-KU","S-VA") if iteration==0 else tuple(given[0][1]))
conflict=json.loads(subprocess.check_output([sys.executable,"next_pair.py",matrix,"--before","S-KU","S-VA","--before","S-VA","S-KU"]))
assert conflict["survivors"]==0
print("contradictory dating evidence",conflict)
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/"bad.csv"
    f.write_text('assemblage,T\na,1\nb,"1\n')
    res=subprocess.run([sys.executable,"next_pair.py",str(f)],capture_output=True,text=True)
    assert res.returncode==2 and "Traceback" not in res.stderr
    print("malformed quoted CSV",res.returncode,res.stderr.strip().splitlines()[-1])
