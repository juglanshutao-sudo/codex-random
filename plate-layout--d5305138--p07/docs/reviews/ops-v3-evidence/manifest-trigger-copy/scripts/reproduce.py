"""Execute the declared V1 matrix, reopen, replay and manual-selection workflow."""
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from plate_layout import __version__
from plate_layout.io import read_json, write_json
from plate_layout.verify import verify_plan
import reportlab

EVIDENCE=ROOT/"evidence"; EVIDENCE.mkdir(exist_ok=True)
COMMANDS=[]


def run(name,args,expected=0):
    command=[sys.executable,"-m","plate_layout",*args]
    start=time.perf_counter(); result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding="utf-8")
    elapsed=time.perf_counter()-start
    log=EVIDENCE/f"{name}.txt"
    log.write_text("COMMAND: "+" ".join(command)+"\n\nSTDOUT\n"+result.stdout+"\nSTDERR\n"+result.stderr+f"\nEXIT: {result.returncode}\nELAPSED_SECONDS: {elapsed:.6f}\n",encoding="utf-8")
    COMMANDS.append({"name":name,"argv":command,"expected_exit":expected,"actual_exit":result.returncode,"elapsed_seconds":elapsed,"log":str(log.relative_to(ROOT))})
    print(f"{name}: exit {result.returncode}; {elapsed:.3f}s",flush=True)
    if result.returncode!=expected: raise RuntimeError(f"Unexpected exit; inspect {log}")


cases=[("96","kinase-96.json",20261202,6,20000),("384","screen-384.json",384,6,30000),
       ("custom","custom-24.json",2406,6,12000),("empty","empty-6.json",6,1,0),("unicode","unicode-6.json",7,1,0)]
summaries=[]
for name,spec,seed,candidates,iterations in cases:
    folder=Path("examples")/f"output-{name}"
    run(f"run-{name}",["plan",f"examples/{spec}","--seed",str(seed),"--candidates",str(candidates),"--iterations",str(iterations),"--out",str(folder),"--force"])
    plan=read_json(ROOT/folder/"plan.json"); report=verify_plan(plan,ROOT/folder/"wells.csv")
    if not report["valid"]: raise RuntimeError(report["errors"])
    summaries.append({"case":name,"spec":f"examples/{spec}","bundle":str(folder),"plan_sha256":plan["plan_sha256"],"spec_sha256":plan["spec_sha256"],"independent_validation":report["valid"],"metrics":plan["result"]["metrics"],"selected_candidate":plan["result"]["selected_candidate"],"feasible_candidates":sum(c["feasible"] for c in plan["result"]["candidates"])})
run("infeasible-adjacency",["plan","examples/infeasible-adjacency.json","--out","tmp/should-not-exist","--failure-report","evidence/infeasible-adjacency.json","--force"],2)
failure=read_json(EVIDENCE/"infeasible-adjacency.json")
if failure["status"]!="proven_infeasible": raise RuntimeError("Expected mathematical impossibility proof")
run("reopen-96",["export","examples/output-96/plan.json","--out","tmp/reopened-96","--force"])
comparisons=[]
for source in sorted((ROOT/"examples/output-96").iterdir()):
    if not source.is_file(): continue
    a=source.read_bytes(); b=(ROOT/"tmp/reopened-96"/source.name).read_bytes()
    comparisons.append({"file":source.name,"identical_bytes":a==b,"sha256":hashlib.sha256(a).hexdigest()})
if not all(c["identical_bytes"] for c in comparisons): raise RuntimeError("Reopened bundle is not byte-identical")
run("replay-96",["plan","examples/kinase-96.json","--seed","20261202","--candidates","6","--iterations","20000","--formats","csv","--out","tmp/replayed-96","--force"])
same=(ROOT/"examples/output-96/plan.json").read_bytes()==(ROOT/"tmp/replayed-96/plan.json").read_bytes()
if not same: raise RuntimeError("Same-version same-seed frozen plan differs")
run("compare-candidates",["compare","examples/output-96/plan.json","examples/output-custom/plan.json","--out","evidence/candidate-comparison.csv","--force"])
p=read_json(ROOT/"examples/output-96/plan.json"); chosen=[c["candidate"] for c in p["result"]["candidates"] if c["feasible"]][-1]
run("select-candidate",["select","examples/output-96/plan.json","--candidate",str(chosen),"--reason","Demonstrate explicitly recorded manual candidate choice","--out","tmp/manually-selected","--force"])
manual=read_json(ROOT/"tmp/manually-selected/plan.json"); manual_ok=verify_plan(manual,ROOT/"tmp/manually-selected/wells.csv")["valid"]
if not manual_ok or manual["result"]["selection_policy"]!="manual_candidate" or manual["result"]["parent_plan_sha256"]!=p["plan_sha256"]: raise RuntimeError("Manual selection provenance failed")
write_json(EVIDENCE/"v1-results.json",{"schema_version":1,"stage":"restored V1; current execution, not historical logs","software_version":__version__,"python":platform.python_version(),"reportlab":reportlab.Version,"cases":summaries,"commands":COMMANDS,"reopened_96":comparisons,"same_seed_frozen_plan_identical":same,"manual_candidate_selection_verified":manual_ok,"negative_case_status":failure["status"]},True)
print("All five bundles, independent CSV audits, impossible case, reopened bytes, seed replay and manual provenance passed.")
