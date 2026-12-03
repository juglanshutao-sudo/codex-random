"""Independent scalar 0/1 enumeration of the nearest under-budget repair."""
import itertools as it
import json, subprocess, sys
from pathlib import Path
folder=Path(sys.argv[1]).resolve(); case=folder/'examples/04-short.json'
p=json.loads(case.read_text()); slots=list(p["slots"]); scores=[]
for ia,ib in it.product(*[range(len(p["slots"][s]["choices"])) for s in slots]):
    ls=[list(x) for x in p["layers"]]
    for key,j in zip(slots,(ia,ib)):
        opt=p["slots"][key]
        if opt["choices"][j]:
            ls[opt["layer"]].append(opt["choices"][j])
    failures=[]
    for row in it.product([0,1],repeat=5):
        out=list(row)
        for l in ls:
            for a,b in l:
                out[a],out[b]=min(out[a],out[b]),max(out[a],out[b])
        if out!=sorted(row):failures.append(("".join(map(str,row)),"".join(map(str,out))))
    edits=(ia>0)+(ib>0)
    scores.append((edits,len(failures),ia,ib))
    if len(failures)==1: print("single remaining witness",failures)
q=json.loads(subprocess.check_output([sys.executable,"-B",str(folder/'ward.py'),"diagnose",str(case)]))
assert min(f for e,f,*x in scores if e<=p["budget"])==q["diagnosis"]["closest_within_budget"]["failed"]
assert min(e for e,f,*x in scores if not f)==2
print("cost / failed / first choice / second choice",scores)
