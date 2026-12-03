"""Run from the project directory; independent finite field count on V2 and V3."""
import csv
import itertools
import json
import subprocess
import sys
import tempfile
from collections import Counter,defaultdict
from pathlib import Path
from functools import reduce
from operator import xor

def span(vectors):
    return {reduce(xor, chosen, 0) for size in range(len(vectors)+1) for chosen in itertools.combinations(vectors,size)}

def wire(bits,order,d):
    return [(bits>>i)&1 for i in order]+[sum((bits>>i)&1 for i in range(g*d,(g+1)*d))%2 for g in range(len(order)//d)]
small_orders={'contiguous':[0,1,2,3,4,5],'round_robin':[0,2,4,1,3,5],'shifted':[0,2,4,3,5,1]}
with tempfile.TemporaryDirectory() as temp:
    f=Path(temp)/'case.json'
    masks=[[0,6],[0,1,2,6],[0,1,2,3,4,5],[3,4,5,6,7,8],list(range(9)),[]]
    for mask in masks:
        f.write_text(json.dumps(dict(groups=3,depth=2,source_hex="c2ff000117b4",erased_slots=mask)))
        data=json.loads(subprocess.check_output([sys.executable,"-B","loom.py","replay",f]))
        for name,order in small_orders.items():
            candidates={bits for bits in range(64) if all(j in mask or b==0 for j,b in enumerate(wire(bits,order,2)))}
            bases=[sum(1<<i for i in vec) for g in data["layouts"][name]["group_certificates"] for vec in g["toggle_basis"]]
            assert candidates==span(bases) and len(candidates)==1<<len(bases)
    print(len(masks)*3,"candidate sets verified by enumerating all 64 possible source differences")
checked=0
for folder in sorted(Path("evidence/stream").iterdir()):
    conf=json.loads((folder/"stream-design.json").read_text())
    g,d,w,s=[conf[k] for k in ["groups","depth","width","distance"]]
    def group(layout,pos):
        if pos>=g*d:return pos-g*d
        if layout=="contiguous":return pos//d
        if layout=="round_robin":return pos%g
        return (pos%g+pos//g)%g
    dist=Counter()
    for row in csv.DictReader((folder/"stream-phases.csv").open()):
        p=int(row["phase"]); name=row["layout"]; data=Counter(); unavailable=set()
        frames=set()
        for j in [*range(p,p+w), *range(p+s,p+s+w)]:
            block,slot=divmod(j,g*(d+1)); frames.add(block); key=(block,group(name,slot))
            if slot<g*d: data[key]+=1
            else: unavailable.add(key)
        wanted=sum(k for key,k in data.items() if k>1 or key in unavailable)
        assert int(row["unknown"])==wanted and int(row["hit_frames"])==len(frames)
        assert row["region"]==("within" if len(frames)==1 else "across")
        checked+=1;dist[wanted]+=1
    print("burst distance",s,sorted(dist.items()))
print("stream rows independently verified:",checked)
