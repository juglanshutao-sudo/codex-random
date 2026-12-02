"""Exhaustive edge checks for n=3,4; check downloadable records and altered metrics."""
import copy, json, subprocess, sys
from pathlib import Path
from probe import build
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from verify import apply, check

graphs={n:build(n) for n in (3,4)}
records=[(s,k) for n,graph in graphs.items() for s in graph if graph[s] for k in range(1,n+1)]
program="""
import fs from 'node:fs';
import {analyzeLine} from './engine.mjs';
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(([s,k])=>analyzeLine(s,[k])[0])));
"""
data=subprocess.run(["node","--input-type=module","-e",program],cwd=ROOT,input=json.dumps(records),
    text=True,check=True,capture_output=True)
kinds=set()
for (s,k),row in zip(records,json.loads(data.stdout),strict=True):
    graph=graphs[len(s)]
    next_state=apply(s,k)
    choices=[j for j in range(1,len(s)+1) if graph[apply(s,j)]<graph[s]]
    assert row==dict(depth=k,before=graph[s],after=graph[next_state],extra=1+graph[next_state]-graph[s],
        immediateInverse=False,optimalDepths=choices)
    kinds.add(row["extra"])
print(f"All {len(records)} playable edges at n=3,4: distance, regret, and every optimal alternative agree. Observed extra costs {sorted(kinds)}.")
doc=json.loads((ROOT/"evidence/detour-ticket.json").read_text())
print(check(doc))
assert doc["strategy"][0]["optimalDepths"]==[4,5]
assert doc["strategy"][1]["immediateInverse"] and doc["strategy"][1]["extra"]==2
for field, wrong in [("optimalDepths",[5]),("extra",99),("immediateInverse",1)]:
    bad=copy.deepcopy(doc)
    bad["strategy"][0][field]=wrong
    try: check(bad)
    except ValueError: continue
    raise AssertionError("Accepted tampered strategy: "+field)
print("Branch tie preserved; inverse pair diagnosed; three altered certificates rejected.")
