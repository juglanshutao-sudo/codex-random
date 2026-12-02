"""Offline acceptance checks. Uses an independent exhaustive oracle for small matches."""
import csv
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import random
import tempfile

from core import match
from powder import run

base = Path(__file__).resolve().parent


def optimum(xs, ys, tol):
    @lru_cache(None)
    def search(i,j):
        if i==len(xs) or j==len(ys):
            return (0, 0)
        choices=[search(i+1,j),search(i,j+1)]
        if abs(xs[i]-ys[j])<=tol:
            count, cost=search(i+1,j+1)
            choices.append((count+1,cost-abs(xs[i]-ys[j])))
        return max(choices)
    return search(0,0)


def expect_error(work):
    try:
        work()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("expected failure")


rng=random.Random(226)
for _ in range(250):
    xs=sorted(rng.sample(range(25),rng.randrange(0,8)))
    ys=sorted(rng.sample(range(25),rng.randrange(0,8)))
    tol=rng.randrange(0,6)
    selected,_=match(xs,ys,tol)
    assert (len(selected),-sum(abs(xs[i]-ys[j]) for i,j in selected.items()))==optimum(xs,ys,tol)
print("PASS 250 ordered assignments against an exhaustive independent oracle")

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    first=root/"first"
    stats=run(base/"examples/calcite.json",first,{})
    assert [s["matches"] for s in stats["phases"]]==[12,2,0]
    assert (stats["observed"],stats["ambiguous"],stats["unassigned"])==(14,1,1)
    peaks=list(csv.DictReader((first/"peaks.csv").open()))
    assert len([p for p in peaks if p["two_theta"]=="39.48" and p["relation"]=="assigned"])==2
    assert all(p["compatibility"]=="unassigned" for p in peaks if p["two_theta"]=="60.8")
    assert run(first/"session.json",root/"replay",{})==stats
    for name in ["overlay.png","peaks.csv","reflections.csv","outside.csv","summary.json","session.json"]:
        assert (first/name).read_bytes()==(root/"replay"/name).read_bytes(),name
    expect_error(lambda:run(first/"session.json",first,{}))
    (first/"inputs/observed.csv").write_text("two_theta,intensity\n12,10\n")
    expect_error(lambda:run(first/"session.json",root/"tampered",{}))
    assert not (root/"tampered").exists()
    print("PASS real scan, shared 39.48°, unassigned 60.80°, portable byte-identical replay, overwrite/tamper refusal")
    cfg=json.loads((base/"examples/silicon.json").read_text())
    cfg["candidates"][0]["cif"]=str(base/"examples/silicon-25C.cif")
    cfg["peaks"]="input.csv"
    config=root/"input.json"
    config.write_text(json.dumps(cfg))
    (root/"input.csv").write_text("two_theta,intensity\n28.443,100\n6,1\n")
    assert run(config,root/"cropped",{})["outside"]==1
    for data in ("x,y\n","two_theta,intensity\nNaN,3\n","two_theta,intensity\n0,1\n","two_theta,intensity\n"):
        (root/"input.csv").write_text(data)
        expect_error(lambda:run(config,root/"invalid",{}))
    assert not (root/"invalid").exists()
    print("PASS scan bounds, missing headers, NaN, invalid angles and empty input")
    for tol in [.05,.1,.15,.25]:
        sweep=run(base/"examples/calcite.json",root/f"sweep-{tol}",{"tolerance":tol})
        print(f'{tol:.2f}°  matched={[s["matches"] for s in sweep["phases"]]}  shared={sweep["ambiguous"]}  unassigned={sweep["unassigned"]}')
