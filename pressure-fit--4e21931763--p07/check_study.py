"""Independently enumerate all 2^m rounded flow endpoints and refit by ordinary regression."""
import csv
import itertools
import json
import math
from pathlib import Path
import statistics
import subprocess

base=Path(__file__).resolve().parent
source=base/"evidence/dtu/workspace.json"
with (base/"data/dtu-annex-f.csv").open() as handle:
    rows=[(abs(float(r["building_pa"])-.39),float(r["envelope_flow_ls"])) for r in csv.DictReader(handle)]

def predict(pressures,flows,ref):
    slope,intercept=statistics.linear_regression([math.log(p) for p in pressures],[math.log(q) for q in flows])
    return math.exp(intercept+slope*math.log(ref))
def agree(a,b):
    assert math.isclose(a,b,rel_tol=4e-13),(a,b)
for name,ref,cutoff in [("full",50,0),("high",50,52),("outside",25,36)]:
    generated=subprocess.check_output(["node",base/"study.js",source,"1",str(ref),str(cutoff),".1",".1"],text=True)
    calculated=json.loads(generated)["analysis"]
    assert json.loads((base/f"evidence/study-{name}.json").read_text())["analysis"]==calculated
    kept=[(i+1,p,q) for i,(p,q) in enumerate(rows) if p>=cutoff]
    assert calculated["pointIds"]==[i for i,_,_ in kept]
    flows=[q for _,_,q in kept]
    lo,hi=math.inf,0
    for trial in calculated["trials"]:
        pressures=[p+(trial["netShiftPa"] if i==trial["point"] else 0) for i,p,_ in kept]
        x=[math.log(p) for p in pressures]
        a,b=statistics.linear_regression(x,list(map(math.log,flows)))
        agree(math.exp(b+a*math.log(ref)),trial["qRef"])
        # Precompute a reference scalar against each discrete sign choice, then run
        # direct standard-library regression without production influence weights.
        endpoints=list(itertools.product(*[(q-.05,q+.05) for q in flows]))
        candidates=[]
        for rounded in endpoints:
            a,b=statistics.linear_regression(x,list(map(math.log,rounded)))
            candidates.append(math.exp(b+a*math.log(ref)))
        agree(min(candidates),trial["flowLower"]);agree(max(candidates),trial["flowUpper"])
        lo=min(lo,min(candidates));hi=max(hi,max(candidates))
    agree(lo,calculated["combinedScenarioResults"][0]);agree(hi,calculated["combinedScenarioResults"][1])
    print(name, len(kept),"points,",len(calculated["trials"])*2**len(kept),"explicit regressions, extrema",f"{lo:.6f}",f"{hi:.6f}")
invalid=subprocess.run(["node",base/"study.js",source,"1","50","60",".1",".1"],capture_output=True)
assert invalid.returncode!=0
print("Recomputed saved reports, all endpoint minima and maxima, insufficient pressure range: PASS.")
