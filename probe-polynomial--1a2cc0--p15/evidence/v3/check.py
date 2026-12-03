"""Independent consumer trials: receipts and diagnostic claims are intentionally distinct."""
import copy
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from certificate import check

sheet=json.loads((ROOT/"examples/observations.json").read_text())
report=json.loads((ROOT/"evidence/v1/recovered.json").read_text())

def require(out, status, reason=""):
    assert out["status"]==status and reason in out.get("reason",""),out
    return out

with patch("algebra.recover", side_effect=AssertionError), patch("algebra.recurrence",side_effect=AssertionError), patch("algebra.amplitudes",side_effect=AssertionError):
    print("legacy V1 certificate", require(check(sheet,report),"valid_certificate"))
    for path, value, message in [
        (("terms",0,"coefficient"),8,"train[0]"), (("terms",2,"root"),5,"terms[2].root"),
        (("holdout_check",1,"residual"),1,"holdout_check[1].residual"),
        (("characteristic_desc",2),0,"characteristic_desc[2]"),
        (("train_check",1,"predicted"),0,"train_check[1].predicted"),
        (("terms",0,"coefficient"),True,"terms[0].coefficient"), (("status",),"training_only","status")]:
        altered=copy.deepcopy(report)
        ref=altered
        for key in path[:-1]:
            ref=ref[key]
        ref[path[-1]]=value
        result=require(check(sheet,altered),"invalid_certificate",message)
        print("tampered",path,"=>",result["reason"])
    # External party creates 127 candidates without running interpolation.
    p, xs=7,[1,3,2,6]
    tested=0
    for coefficients in itertools.product(range(p), repeat=3):
        support=[(e,c) for e,c in zip(range(4,7),coefficients) if c]
        if len(support)>2:
            continue
        def read(x):
            return sum(c*x**e for e,c in support)%p
        def trace(xs):
            return [dict(x=x,observed=read(x),predicted=read(x),residual=0) for x in xs]
        roots=[3**e%p for e,c in support]
        # Elementary symmetric coefficients, independent of checker's product loop.
        char=([1] if not roots else [1,-roots[0]%p] if len(roots)==1 else [1,-sum(roots)%p,roots[0]*roots[1]%p])
        points=[[x,read(x)] for x in xs]
        hold=[[4,read(4)]]
        data=dict(p=p,g=3,exponents=[4,6],max_terms=2,train=points,holdout=hold)
        cert=dict(status="checked",model=dict(p=p,g=3,exponents=[4,6],max_terms=2,order=6),
                  training_count=4,holdout_count=1,linear_complexity=len(support),
                  terms=[dict(exponent=e,root=r,coefficient=c) for (e,c),r in zip(support,roots)],
                  characteristic_desc=char,train_check=trace(xs),holdout_check=trace([4]))
        require(check(data,cert),"valid_certificate")
        data["holdout"]=[]
        cert.update(status="training_only",holdout_count=0,holdout_check=[])
        require(check(data,cert),"valid_certificate")
        tested+=1
    print("independently built",tested,"GF(7) candidates, valid with held data and training only:",2*tested)

bad_sheet=json.loads((ROOT/"examples/one-changed.json").read_text())
bad_report=json.loads((ROOT/"evidence/v3/one-changed-report.json").read_text())
honest=check(bad_sheet,bad_report)
assert honest["failed_holdout_rows"]==[2] and honest["candidate_status"]=="holdout_mismatch"
print("honest failing holdout",honest)

def cli(*args, data=None):
    return subprocess.run([sys.executable,"-B",str(ROOT/"probe.py"),"check",*map(str,args),"--json"],
                          input=data,text=True,capture_output=True)
one=cli(ROOT/"examples/observations.json","-",data=json.dumps(report))
assert one.returncode==0 and json.loads(one.stdout)["candidate_status"]=="checked"
two=cli(ROOT/"examples/observations.json","-",data=json.dumps(bad_report))
assert two.returncode==1
three=cli("-","-",data=json.dumps({}))
assert three.returncode==2
four=check(sheet,dict(status="short_training"))
assert four["status"]=="unsupported_certificate"
print("CLI checks: valid=0, wrong original observations=1, both stdin=2; diagnostic receipt unsupported")
