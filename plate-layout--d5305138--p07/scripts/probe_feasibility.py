"""Run only the preregistered, known-feasible V3 challenge. Does not change solver."""
import json
from pathlib import Path
import platform
import sys
import time

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from plate_layout import __version__
from plate_layout.core import DesignError, normalize_spec, solve

rows=[]
for nr,nc in [(8,12),(16,24)]:
    # Independent constructive feasibility witness: no solver calls in these checks.
    colors=[(r+c)%2 for r in range(nr) for c in range(nc)]
    assert colors.count(0)==colors.count(1)==nr*nc//2
    edges=[(r*nc+c,r*nc+c+1) for r in range(nr) for c in range(nc-1)]
    edges += [(r*nc+c,(r+1)*nc+c) for r in range(nr-1) for c in range(nc)]
    assert all(colors[a]!=colors[b] for a,b in edges)
    raw={"name":f"Known feasible {nr*nc} checkerboard","plate":{"rows":nr,"columns":nc},
         "samples":[{"sample_id":t,"treatment":t,"biological_replicate":"1","technical_replicates":nr*nc//2} for t in ["A","B"]],
         "constraints":{"no_adjacent_treatment":True}}
    for seed in [0,1,2]:
        start=time.perf_counter(); record={"rows":nr,"columns":nc,"seed":seed,"candidates":2,"iterations_per_candidate":10000,"known_feasible_witness":"(row + column) mod 2","witness_counts":[colors.count(0),colors.count(1)],"witness_edges_checked":len(edges),"witness_verified":True}
        try:
            result=solve(normalize_spec(raw),seed=seed,candidates=2,iterations=10000,method="heuristic")
            record.update(status="feasible",objective=result["metrics"]["objective"],candidate_details=[{k:v for k,v in c.items() if k not in {"metrics","layout","trace"}} for c in result["candidates"]])
        except DesignError as error:
            record.update(status=error.code,message=str(error),candidate_details=error.details)
        record["elapsed_seconds"]=time.perf_counter()-start; rows.append(record)
        print(f"{nr}x{nc} seed {seed}: {record['status']}; best hard {[c.get('best_hard_violations') for c in record['candidate_details']]}; {record['elapsed_seconds']:.3f}s",flush=True)
data={"protocol":"docs/v3-feasibility-probe.md","stage":"restored V1 challenge, current execution","software_version":__version__,"python":platform.python_version(),"results":rows,"feasible_runs":sum(r["status"]=="feasible" for r in rows),"total_runs":len(rows),"interpretation":"Failures on known-feasible witnesses measure bounded heuristic limitations, not mathematical infeasibility."}
(ROOT/"evidence/v3-feasibility-probe.json").write_text(json.dumps(data,indent=2)+"\n")
