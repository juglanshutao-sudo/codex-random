"""Exercise exhaustion and failure witnesses through the public commands."""
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
def cli(args, data=None):
    return subprocess.run([sys.executable,"-B",str(ROOT/"probe.py"),*args],
                          input=json.dumps(data),text=True,capture_output=True)

def recover(train, holdout):
    sheet=dict(p=2,g=1,exponents=[0,0],max_terms=1,train=train,holdout=holdout)
    result=cli(["recover","-","--json"], sheet)
    return result.returncode,json.loads(result.stdout)

args=["plan","--p","2","--g","1","--exponents","0","0","--max-terms","1","--holdout-count"]
ok=cli(args+["1"])
assert ok.returncode==0 and json.loads(ok.stdout)["holdout"]==[[0,None]]
print("GF(2) repeated geometric input; one fresh coordinate",json.loads(ok.stdout)["holdout"])
exhausted=cli(args+["2"])
assert exhausted.returncode==1 and not exhausted.stdout and "only 1" in exhausted.stderr
print("exhausted, exit 1, empty stdout;",exhausted.stderr.strip())
for name,train,held,expected in [
    ("conflict",[[1,0],[1,1]],[], "inconsistent_training"),
    ("trained",[[1,1],[1,1]],[], "training_only"),
    ("held_failure",[[1,1],[1,1]],[[0,0]], "holdout_mismatch"),
    ("all_checked",[[1,1],[1,1]],[[0,1]], "checked")]:
    code,r=recover(train,held)
    assert r["status"]==expected and code==(expected in ["holdout_mismatch","inconsistent_training"])
    if name=="conflict":
        assert r["conflicting_rows"]==[0,1] and r["observed"]==[0,1]
    print(name,r["status"],"different input coordinates",r["distinct_training_points"],
          "remaining field points",r["fresh_field_points"],"conflicting rows",r.get("conflicting_rows"))
