"""Reopen each report and compare both sides against explicit byte-level expectations."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT/"examples/compare"

def span(path,left,right):
    return {"path":path, "start":left, "end":right}

def frame(a,b,obj,spans):
    return {"start":a,"end":b,"value":obj,"spans":spans}

def main():
    results = {}
    for kind,old,new,alphabet in (
        ("split","old-wide","new-narrow","00"),
        ("prefix-invalid","old-pair","new-tag","0001"),
        ("prefix-truncated","old-pair","new-partial","0001")):
        args = [sys.executable, str(ROOT/"duet.py"),"compare",SCHEMAS/(old+".json"),
                SCHEMAS/(new+".json"),"--alphabet",alphabet,"--max-bytes","2"]
        with tempfile.TemporaryDirectory() as scratch:
            file = Path(scratch)/"report.json"
            with file.open("wb") as output:
                subprocess.run(args,stdout=output,check=True)
            case = json.loads(file.read_bytes())
        assert case == json.loads((ROOT/f"evidence/v2/after-{kind}.json").read_bytes())
        before = json.loads((ROOT/f"evidence/v2/before-{kind}.json").read_bytes())
        assert all(case[k] == before[k] for k in ("tested","hex","max_bytes","alphabet","budget","status"))
        assert case["old"]["frame"] == case["old"]["frames"][0]
        assert len(case["old"]["frames"]) == 1
        if kind=="split":
            assert case["old"]["frames"] == [frame(0,2,{"sample":0},[span("$.sample",0,2)])]
            assert case["new"]["frames"] == [frame(i,i+1,{"sample":0},[span("$.sample",i,i+1)]) for i in (0,1)]
            assert case["new"]["error"] == {"code":"frame-count","count":2,"path":"$","offset":1}
        else:
            assert case["old"]["frames"] == [frame(0,2,{"first":0,"second":1},[span("$.first",0,1),span("$.second",1,2)])]
            assert case["new"]["frames"] == [frame(0,1,{"kind":0,"body":{}},[span("$.kind",0,1),span("$.body",1,1)])]
            err = case["new"]["error"]
            assert err["spans"]==[span("$.kind",1,2)] and err["offset"] == 2
            assert (err["code"],err["path"]) == (("unknown-tag","$.body") if kind=="prefix-invalid" else ("truncated","$.body.sample"))
        results[kind]={"hex":case["hex"],"tested":case["tested"],"new_frames":len(case["new"]["frames"]),
                       "error":case["new"]["error"]}
    print(json.dumps(results,indent=2))

if __name__ == "__main__":
    main()
