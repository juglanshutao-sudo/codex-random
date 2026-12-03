"""Run against the frozen CLI. Independently count six-cell endpoint outcomes."""
from itertools import product
from pathlib import Path
import json, shutil, subprocess, sys, tempfile

root=Path(sys.argv[1]).resolve()
def run(program,*args,expected=0):
    p=subprocess.run([sys.executable,"-B",str(root/program),*map(str,args)],capture_output=True,text=True)
    assert p.returncode==expected,(p.returncode,p.stderr)
    return p.stdout
with tempfile.TemporaryDirectory() as work:
    d=Path(work);src=d/"input.loom"
    src.write_text("canvas 6 1 n\nink n #000000\nink a #ff0000\nink b #00ff00\nink c #0000ff\ntile t\naa\nend\ndraw s t 0 0 3 2 0 x\n")
    args=(src,"--want","0,0=b","--want","5,0=c","--pin","2,0","--pin","3,0")
    report=json.loads(run("search.py",*args))
    expected=set()
    for left,right in product(["ba","bb"],["ac","cc"]):
        expected.add(left+"aa"+right)
    frames=set(); orders=set()
    for i,path in enumerate(report["paths"],1):
        receipt=d/("r"+str(i)+".json");out=d/("s"+str(i)+".loom")
        run("search.py",*args,"--pick",i,"--out",receipt)
        run("paths.py","replay",src,receipt,"--write",out)
        frame=run("retrace.py","render",out).strip()
        assert frame==path["after"][0]
        frames.add(frame);orders.add(tuple(x["want"] for x in path["steps"]))
    assert frames==expected and len(orders)==2 and len(report["paths"])==8
    print("8 receipts independently reopened; orders",len(orders),"possible output rasters",sorted(frames))
    limited=json.loads(run("search.py",*args,"--budget",1))
    shallow=json.loads(run("search.py",*args,"--depth",1))
    assert limited["stop"]=="budget" and shallow["stop"]=="domain_complete_within_depth" and shallow["kept"]==0
    src.write_text(src.read_text()+"// changed byte identity\n")
    run("paths.py","replay",src,receipt,"--write",d/"stale.loom",expected=2)
    assert not (d/"stale.loom").exists()
    print("budget exhaustion, one-step domain exhaustion and changed-source rejection distinguished")
