import json,math,pathlib,subprocess,tempfile
import numpy as np
with tempfile.TemporaryDirectory() as td:
    arrays=[]
    for design in ("0,2,4,6","10000000000000000,10000000000000002,10000000000000004,10000000000000006"):
        file=pathlib.Path(td)/"trial.npz"
        g=json.loads(subprocess.check_output(["python","-B","run.py","--seed","311","--reps","16000","--design="+design,"--raw",str(file)]))
        with np.load(file) as f:
            arrays.append(f["stats"].copy())
    assert np.array_equal(*arrays)
    print("all 16000 x 3 raw a,b,s values match bitwise")
    for lo,hi in [("-1","1"),("1","inf"),("-inf","inf")]:
        run=json.loads(subprocess.check_output(["python","-B","run.py","--design=-1,-1,-1,-1,-1,-1,1,1,1,1,1,1","--interval",lo,hi,"--reps","1024"]))
        r=next(x for x in run["domains"] if x["domain"]=="interval")
        print(lo,hi,{k:v for k,v in r.items() if k in ["t_exact","WH_exact","restricted_exact","restricted_critical","restricted_hits"]})
        if lo=="-1":
            assert abs(r["restricted_critical"]-2.745438290)<1e-9
            assert abs(r["t_exact"]-.886147766)<1e-9
            assert abs(r["WH_exact"]-.958762643)<1e-9
