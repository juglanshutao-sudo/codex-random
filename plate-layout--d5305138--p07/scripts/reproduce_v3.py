"""Current V3 end-to-end matrix. Historical V1 outputs and failures stay untouched."""
import copy
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/"scripts"))
from plate_layout import __version__
from plate_layout.core import DesignError, Problem, digest, normalize_spec, solve
from plate_layout.feasibility import initialize
from plate_layout.io import freeze, read_json, read_spec
from plate_layout.verify import verify_plan
from check_v3_oracle import Oracle

OUT=ROOT/"evidence/v3"; OUT.mkdir(parents=True,exist_ok=True)
if (OUT/"results-primary.json").exists(): raise SystemExit("Primary result already exists; preserve it and use a separate checkout/output for a recheck.")
commands=[]


def cli(name,args,expected=0):
    argv=[sys.executable,"-m","plate_layout",*args]; start=time.perf_counter()
    r=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True)
    elapsed=time.perf_counter()-start
    log=OUT/(name+".txt"); log.write_text("COMMAND: "+" ".join(argv)+"\nSTDOUT\n"+r.stdout+"\nSTDERR\n"+r.stderr+f"\nEXIT: {r.returncode}\nSECONDS: {elapsed:.6f}\n")
    commands.append({"name":name,"argv":argv,"exit":r.returncode,"expected_exit":expected,"elapsed_seconds":elapsed,"log":str(log.relative_to(ROOT))})
    print(f"{name}: exit {r.returncode}, {elapsed:.3f}s",flush=True)
    if r.returncode!=expected: raise RuntimeError(f"Unexpected CLI outcome: {log}")


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


# Same fixtures/seeds/swaps as the original negative challenge. Initialization
# adds an explicit additional node/work budget; this is not equal compute effort.
comparison=[]
for size in [96,384]:
    raw=read_json(ROOT/f"examples/v3/strict-{size}.json"); spec=normalize_spec(raw); oracle=Oracle(raw)
    parity=[(r+c)%2 for r in range(spec["plate"]["rows"]) for c in range(spec["plate"]["columns"])]
    cursor=[0,size//2]; witness=[]
    for group in parity: witness.append(cursor[group]); cursor[group]+=1
    if not oracle.valid(witness): raise RuntimeError("Independent parity witness failed")
    for seed in [0,1,2]:
        for mode in ["random","hybrid"]:
            start=time.perf_counter(); entry={"size":size,"seed":seed,"initializer":mode,"candidates":2,"soft_swaps_per_candidate":10000,"feasibility_nodes_per_candidate":20000,"feasibility_work_per_candidate":5000000,"known_witness_valid":True,"physical_edges_checked":len(oracle.edges)}
            try:
                result=solve(spec,seed,2,10000,"heuristic",mode); plan=freeze(spec,result); valid=verify_plan(plan)["valid"] and oracle.valid(result["layout"])
                entry.update(status="feasible",objective=result["metrics"]["objective"],independently_valid=valid,initializations=[c["initialization"] for c in result["candidates"]])
                if not valid: raise RuntimeError("Successful comparison layout failed independent validation")
            except DesignError as error: entry.update(status=error.code,details=error.details)
            entry["elapsed_seconds"]=time.perf_counter()-start; comparison.append(entry)
            print(f"challenge {size} seed {seed} {mode}: {entry['status']}",flush=True)
            if mode=="hybrid" and entry["status"]!="feasible": raise RuntimeError("Primary checkerboard acceptance failed")
(OUT/"checkerboard-comparison.json").write_text(json.dumps({"comparison_note":"Same soft-swap budget; structured mode adds separately reported feasibility work. Old V1 logs remain unchanged.","runs":comparison},indent=2)+"\n")

cases=[]
for name,seed,iterations,formats in [("strict-96",0,10000,"csv,svg,pdf"),("strict-384",0,10000,"csv,svg,pdf"),("holes-96",7,5000,"csv,svg,pdf"),("multicolor-24",17,5000,"csv,svg,pdf"),
                                   ("biological-16",5,3000,"csv"),("mixed-24",31,5000,"csv"),("disconnected-9",11,1000,"csv"),("odd-25",25,1000,"csv"),("four-color-96",96,1000,"csv")]:
    folder=f"examples/v3/output-{name}"
    cli("plan-"+name,["plan",f"examples/v3/{name}.json","--seed",str(seed),"--candidates","2","--iterations",str(iterations),"--method","heuristic","--out",folder,"--formats",formats])
    plan=read_json(ROOT/folder/"plan.json"); raw=read_json(ROOT/f"examples/v3/{name}.json")
    if not Oracle(raw).valid(plan["result"]["layout"]): raise RuntimeError("Physical oracle rejected CLI output")
    cli("validate-"+name,["validate",f"{folder}/plan.json","--csv",f"{folder}/wells.csv"])
    reopened=f"tmp/v3/reopened-{name}"
    cli("reopen-"+name,["export",f"{folder}/plan.json","--out",reopened,"--formats",formats])
    checks=[{"file":p.name,"identical":p.read_bytes()==(ROOT/reopened/p.name).read_bytes(),"sha256":sha(p)} for p in sorted((ROOT/folder).iterdir()) if p.is_file()]
    if not all(c["identical"] for c in checks): raise RuntimeError("Same-version reopened bundle bytes differ")
    cases.append({"name":name,"bundle":folder,"formats":formats,"plan_sha256":plan["plan_sha256"],"spec_sha256":plan["spec_sha256"],"metrics":plan["result"]["metrics"],"initializations":[c["initialization"] for c in plan["result"]["candidates"]],"reopen":checks})

for name in ["infeasible-parity-10","infeasible-counts-25"]:
    cli(name,["plan",f"examples/v3/{name}.json","--method","heuristic","--out",f"tmp/v3/{name}","--failure-report",f"evidence/v3/{name}.json"],2)
    failure=read_json(OUT/(name+".json"))
    if failure["status"]!="proven_infeasible": raise RuntimeError("Expected component proof")
cli("bounded-unknown",["plan","examples/v3/multicolor-24.json","--seed","0","--method","heuristic","--candidates","1","--iterations","0","--feasibility-nodes","0","--out","tmp/v3/bounded-unknown","--failure-report","evidence/v3/bounded-unknown.json"],2)
if read_json(OUT/"bounded-unknown.json")["status"]!="search_exhausted": raise RuntimeError("Unknown was misreported")
cli("replay-strict-96",["plan","examples/v3/strict-96.json","--seed","0","--candidates","2","--iterations","10000","--method","heuristic","--out","tmp/v3/replayed-strict-96","--formats","csv"])
if (ROOT/"examples/v3/output-strict-96/plan.json").read_bytes()!=(ROOT/"tmp/v3/replayed-strict-96/plan.json").read_bytes(): raise RuntimeError("Fixed seed replay changed")
cli("compare",["compare","examples/v3/output-strict-96/plan.json","tmp/v3/replayed-strict-96/plan.json","--out","evidence/v3/candidate-comparison.csv"])
cli("manual-select",["select","examples/v3/output-strict-96/plan.json","--candidate","1","--reason","Review alternate feasible initial witness","--out","tmp/v3/manual-selected"])
cli("manual-validate",["validate","tmp/v3/manual-selected/plan.json","--csv","tmp/v3/manual-selected/wells.csv"])

# Original V1 frozen documents remain valid without invoking any new search.
legacy=[]
for name in ["96","384","custom","empty","unicode"]:
    p=read_json(ROOT/f"examples/output-{name}/plan.json"); report=verify_plan(p,ROOT/f"examples/output-{name}/wells.csv")
    if not report["valid"]: raise RuntimeError(report["errors"])
    legacy.append({"case":name,"plan_sha256":p["plan_sha256"],"valid":True})
cli("legacy-reexport",["export","examples/output-96/plan.json","--out","tmp/v3/legacy-reexport","--formats","csv,svg,pdf"])
for name,source,seed,steps in [("original-96","kinase-96.json",20261202,20000),("original-384","screen-384.json",384,30000)]:
    cli("plan-"+name,["plan","examples/"+source,"--seed",str(seed),"--candidates","6","--iterations",str(steps),"--out","examples/v3/output-"+name,"--formats","csv"])
    cli("validate-"+name,["validate",f"examples/v3/output-{name}/plan.json","--csv",f"examples/v3/output-{name}/wells.csv"])

# Clearly labeled extra stress, not substituted for the six preregistered cases.
stress=[]
raw=read_json(ROOT/"examples/v3/four-color-384.json"); oracle=Oracle(raw)
groups=[(r+c)%4 for r in range(16) for c in range(24)]; cursor=[0,96,192,288]; witness=[]
for g in groups: witness.append(cursor[g]); cursor[g]+=1
if not oracle.valid(witness): raise RuntimeError("Independent four-color Latin witness failed")
for seed in [0,1,2]:
    start=time.perf_counter(); result=initialize(Problem(normalize_spec(raw)),seed)
    if result["status"]=="infeasible" or (result["status"]=="feasible" and not oracle.valid(result["layout"])): raise RuntimeError("Extra stress violated a known witness")
    stress.append({"case":"four-color-384","initializer_seed":seed,"known_latin_witness_valid":True,"elapsed_seconds":time.perf_counter()-start,**{k:v for k,v in result.items() if k!="layout"}})
(OUT/"extra-four-color-stress.json").write_text(json.dumps(stress,indent=2)+"\n")

# Resealed initialization-specific counterexamples.
original=read_json(ROOT/"examples/v3/output-multicolor-24/plan.json"); attacks=[]
for name in ["duplicate_initial_unit","fake_initial_score","invalid_budget","fake_status"]:
    p=copy.deepcopy(original); c=p["result"]["candidates"][0]
    if name=="duplicate_initial_unit": c["initial_layout"][0]=c["initial_layout"][1]
    elif name=="fake_initial_score": c["initial_objective"]=-10
    elif name=="invalid_budget": c["initialization"]["nodes"]=c["initialization"]["node_limit"]+1
    else: c["initialization"]["status"]="not_requested"
    p["plan_sha256"]=digest({k:v for k,v in p.items() if k!="plan_sha256"}); report=verify_plan(p)
    if report["valid"] or any("SHA" in error for error in report["errors"]): raise RuntimeError("Resealed initialization attack not rejected semantically")
    attacks.append({"mutation":name,"hash_recomputed":True,"accepted":False,"errors":report["errors"]})
(OUT/"initialization-adversarial.json").write_text(json.dumps(attacks,indent=2)+"\n")
result={"stage":"V3 actual execution; historical V1 evidence retained","version":__version__,"python":platform.python_version(),"protocol":"docs/v3-validation-protocol.md","checkerboard_runs":comparison,"cases":cases,"commands":commands,"same_seed_identical":True,"legacy_frozen_plans":legacy,"additional_stress_file":"evidence/v3/extra-four-color-stress.json","initialization_attacks_rejected":len(attacks)}
(OUT/"results-primary.json").write_text(json.dumps(result,indent=2)+"\n")
print("V3 primary CLI matrix, seeded replay, independent witnesses, reopening, legacy compatibility and falsification passed.",flush=True)
