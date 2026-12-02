"""Run from project directory. Uses the public API only via subprocess."""
import csv
import itertools
import json
import random
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path
from statistics import mean

def invoke(*args,status=0):
    res=subprocess.run([sys.executable,"-B","burst.py",*map(str,args)],text=True,capture_output=True)
    assert res.returncode==status,res
    return json.loads(res.stdout) if status==0 else res.stderr.strip()

def oracle(rec,cap):
    data=rec["samples"]
    n=len(data)
    opts=[]
    for switches in itertools.product((0,1),repeat=n-1):
        cuts=[i for i,v in enumerate(switches,1) if v]
        bounds=list(zip([0]+cuts,cuts+[n]))
        if any(b-a<rec["min_length"] for a,b in bounds):
            continue
        best=[]
        for a,b in bounds:
            scores=[]
            for lev in rec["levels"]:
                costs=[(Fraction(x)-Fraction(lev))**2 for x in data[a:b]]
                scores.append((sum(min(c,Fraction(cap)) if cap is not None else c for c in costs),lev))
            best.append(min(scores))
        objective=sum(v[0] for v in best)+len(cuts)*Fraction(rec["penalty"])
        opts.append((objective,cuts,bounds,[v[1] for v in best]))
    return min(item[0] for item in opts)
main=Path(sys.argv[1])
for n in ("protocol.json","sample.json","trials.csv","cells.csv","summary.json"):
    assert (main/n).read_bytes()==(Path("results")/n).read_bytes()
assert invoke("fit","results/sample.json")==json.loads(Path("results/sample-fit.json").read_text())
print("Default five study files and sample-fit object match the pinned evidence.")
rows=list(csv.DictReader((main/"trials.csv").open()))
for mode in ["squared","capped"]:
    r=[v for v in rows if v["kind"]=="artifact" and int(v["duration"])==1 and v["loss"]==mode]
    print("one-sample",mode,"N",len(r),"extra",mean(int(i["extra_cuts"]) for i in r),"step hits",sum(int(i["step_hit"]) for i in r))
rng=random.Random(39942)
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    fn=tmp/"rec.json"
    for i in range(45):
        rec={"samples":[rng.choice([-1,-.5,0,.25,1,2]) for _ in range(rng.randrange(2,9))],
             "levels":[-1,0,.25,2],"penalty":rng.choice([0,.25,1,2]),"cap":rng.choice([.125,.5,4])}
        rec["min_length"]=rng.randrange(1,len(rec["samples"])+1)
        fn.write_text(json.dumps(rec))
        fit=invoke("fit",fn)
        for mode in fit:
            cap=None if mode=="squared" else rec["cap"]
            assert fit[mode]["objective"]==oracle(rec,cap)
            seg=fit[mode]["segments"]
            assert seg[0]["start"]==0 and seg[-1]["stop"]==len(rec["samples"])
            assert all(s["stop"]-s["start"]>=rec["min_length"] for s in seg)
            assert all(a["stop"]==b["start"] for a,b in zip(seg,seg[1:]))
            cost=rec["penalty"]*(len(seg)-1)
            for s in seg:
                for value in rec["samples"][s["start"]:s["stop"]]:
                    sq=(value-s["level"])**2
                    cost+=min(sq,cap) if cap is not None else sq
            assert cost==fit[mode]["objective"]
    print("All 90 objective/witness checks passed by exhaustive enumeration on fresh small records.")
    rec["min_length"]=0
    fn.write_text(json.dumps(rec))
    print("Malformed record",invoke("fit",fn,status=2))
    p=json.loads(Path("protocol.json").read_text())
    p.update(noise_sd=0,seed_count=3,seed_start=100300,duration_grid=list(range(1,9)),pulse_levels=[5])
    for penalty in [4,6]:
        p["penalty"]=penalty
        fn.write_text(json.dumps(p))
        rep=invoke("study",tmp/f"study{penalty}","--protocol",fn)
        print("Dense noiseless grid, lambda",penalty,rep["thresholds"])
        assert [r["first_tested_majority"] for r in rep["thresholds"]]==([1,4] if penalty==4 else [1,6])
