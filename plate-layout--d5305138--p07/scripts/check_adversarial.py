"""Save actual semantic rejection evidence even after an attacker recomputes SHA."""
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from plate_layout.verify import verify_plan

original=json.loads((ROOT/"examples/output-96/plan.json").read_text())
def reseal(plan):
    body={k:v for k,v in plan.items() if k!="plan_sha256"}
    data=json.dumps(body,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    plan["plan_sha256"]=hashlib.sha256(data).hexdigest()

cases=[]
p=copy.deepcopy(original); p["result"]["metrics"]["objective"]=-1
cases.append(("selected score set to -1",p))
p=copy.deepcopy(original); occupied=[i for i,u in enumerate(p["result"]["layout"]) if u>=0]
p["result"]["layout"][occupied[0]]=p["result"]["layout"][occupied[1]]
cases.append(("duplicate one selected sample unit and omit another",p))
p=copy.deepcopy(original); p["result"]["candidates"][0]["metrics"]["row_association"]["chi_square"]=100
cases.append(("candidate row chi-square forged",p))
records=[]
for name,plan in cases:
    reseal(plan); report=verify_plan(plan)
    if report["valid"]: raise RuntimeError(f"Verifier accepted {name}")
    if any("SHA" in error for error in report["errors"]): raise RuntimeError("Counterexample should pass byte-hash check and fail semantics")
    records.append({"mutation":name,"plan_hash_recomputed":True,"mutated_plan_sha256":plan["plan_sha256"],"accepted":report["valid"],"errors":report["errors"]})
    print(name+": rejected semantically")
(ROOT/"evidence/independent-adversarial.json").write_text(json.dumps({"source_plan_sha256":original["plan_sha256"],"verifier":"plate_layout/verify.py, standard library only, no solver imports","results":records},indent=2)+"\n")
