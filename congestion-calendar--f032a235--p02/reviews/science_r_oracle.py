"""Reviewer's independent time-indexed binary MILP and CLI boundary examples."""
import csv
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

root = Path(sys.argv[1]).resolve()


def cli(*args):
    return subprocess.check_output([sys.executable, "-B", *args],cwd=root,text=True)


def independent_optimal(data):
    jobs = data["tasks"]
    durations = [j["duration"] for j in jobs]
    resources = data["capacity"]
    horizon = sum(durations)
    # Binary variables x[j,t] plus the integer makespan in the final position.
    choices = [(j,t) for j,d in enumerate(durations) for t in range(horizon-d+1)]
    ids = {job["id"]:j for j,job in enumerate(jobs)}
    constraints = []
    def row(pairs, lo, hi):
        constraints.append((dict(pairs),lo,hi))
    for j,job in enumerate(jobs):
        row(((k,1) for k,(a,t) in enumerate(choices) if a==j),1,1)
        finish=[(k,t+durations[j]) for k,(a,t) in enumerate(choices) if a==j]
        row(finish+[(len(choices),-1)],-np.inf,0)
        for pred in job.get("after",[]):
            before=ids[pred]
            pairs=[(k,t) for k,(a,t) in enumerate(choices) if a==before]
            pairs.extend((k,-t) for k,(a,t) in enumerate(choices) if a==j)
            row(pairs,-np.inf,-durations[before])
    for name,capacity in resources.items():
        for time in range(horizon):
            row(((k,jobs[j]["demand"][name]) for k,(j,t) in enumerate(choices) if t<=time<t+durations[j]),0,capacity)
    A=lil_matrix((len(constraints),len(choices)+1))
    low,high=[],[]
    for i,(coeff,lo,hi) in enumerate(constraints):
        for col,val in coeff.items():
            A[i,col]=val
        low.append(lo)
        high.append(hi)
    cost=np.zeros(len(choices)+1)
    cost[-1]=1
    bounds=Bounds(0,[1]*len(choices)+[horizon])
    result=milp(cost,integrality=np.ones_like(cost),bounds=bounds,
                constraints=LinearConstraint(A.tocsr(),low,high),options={"mip_rel_gap":0})
    assert result.success and result.mip_gap==0
    return round(result.fun)


with TemporaryDirectory() as temp:
    n=2**54
    fixtures=[("switch", {"capacity":{"x":n},"tasks":[{"id":s,"duration":2 if s=="A" else 1,
              "demand":{"x":n-(s=="A")}} for s in "ABCD"]}),
              ("scarce",{"capacity":{"x":n,"y":n},"tasks":[{"id":"A","duration":1,"demand":{"x":n-1,"y":0}},
                        {"id":"B","duration":1,"demand":{"x":0,"y":n}}]})]
    for rule,data in fixtures:
        project,plan=Path(temp)/"p.json",Path(temp)/"plan.json"
        project.write_text(json.dumps(data))
        cli("cli.py","plan",str(project),"--rule",rule,"--out",str(plan))
        first=json.loads(plan.read_text())["decisions"][0]
        print("boundary",rule,"=>",first["branch"],first["job"],first["resource"])
for r in csv.DictReader((root/"results/exact.csv").open()):
    raw=json.loads(cli("generate.py",r["tasks"],r["resources"],r["network"],r["demand"],r["seed"]))
    optimum=independent_optimal(raw)
    assert optimum==int(r["lower"])==int(r["upper"])
    print("MILP",r["seed"],optimum)
