"""Independent CLI checks. From the project root: python3 /path/to/check.py"""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, io, json, shlex, subprocess, sys
root = Path.cwd()
tmp_dir = TemporaryDirectory()
tmp = Path(tmp_dir.name)
def run(*args, rc=None, details=True):
    command = [str(a) for a in args]
    p = subprocess.run(command, capture_output=True, text=True)
    print("$", shlex.join(command).replace(str(tmp), "$TMP"), "=>", p.returncode)
    if details:
        print((p.stdout + p.stderr).replace(str(tmp), "$TMP").strip())
    if rc is not None and p.returncode != rc:
        raise RuntimeError(f"expected {rc}: {p.stderr}")
    return p
def cli(script, *args, **kw):
    return run(sys.executable, "-B", script, *args, **kw)
def obj(path):
    return json.loads(Path(path).read_bytes())
def put(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False))
def records(path):
    with Path(path).open(newline="") as src:
        return list(csv.DictReader(src))
print(sys.version)
from decimal import Decimal as D
from itertools import product
import random
raw=root/"examples"
case=obj(raw/"triangle-feasible.json")
case["reference"]["file"]=str(raw/case["reference"]["file"])
case["marks"].update(file="marks.csv",source="assessor: generated integer bounds",step_m="0.0001")
obs=dict(case["observations"][0],id="axis", **{"from":"MLLW","to":"MHW"})
case["observations"]=[obs]
put(tmp/"case.json",case)
names=["MLLW","MSL","MHW"]
nom=[18220,27730,34160]   # 0.0001 m per integer; actual MDAPI at SF station.
edges=[(0,1),(1,2),(0,2)]
def metres(i): return D(i)*D(".0001")
rng=random.Random(117)
cases=[(4,4,-4),(0,0,0),(2,2,1),(3,2,2)] 
cases.extend(tuple(rng.randint(-4,4) for _ in range(3)) for _ in range(24))
feasible=conflicts=0
for run_no, shifts in enumerate(cases):
    centers=[nom[j]-nom[i]+v for (i,j),v in zip(edges,shifts)]
    hdr="station,epoch,unit,mark,datum_a,height_a,datum_b,height_b"
    markrows=[]
    for k,((i,j),v) in enumerate(zip(edges,centers)):
        if (k+run_no)%2: i,j,v=j,i,-v
        markrows.append(f"9414290,1983-2001,m,S{k},{names[i]},{metres(30000+v):f},{names[j]},3.0000")
    (tmp/"marks.csv").write_text("\n".join([hdr,*markrows])+"\n")
    # Each reference admits ±0.0005 m. The difference matrix has integer vertices
    # at this unit, so a bounded optimum always occurs on this enumerated grid.
    true=[]
    for off in product(range(-5,6),repeat=3):
        if all(abs(off[j]-off[i]-v)<=1 for (i,j),v in zip(edges,shifts)):
            true.append(nom[2]+off[2]-nom[0]-off[0])
    rep=tmp/f"r{run_no}.json"
    p=cli("pier.py","audit",tmp/"case.json","--save",rep,rc=0 if true else 2,details=False)
    net=obj(rep)["result"]["network"]
    if true:
        span=net["rise_ranges"][0]
        assert (D(span["lower_m"]),D(span["upper_m"])) == (metres(min(true)),metres(max(true)))
        assert sum(D(e["upper_m"]) for e in span["upper_path"])==D(span["upper_m"])
        assert sum(D(e["upper_m"]) for e in span["reverse_upper_path"])==-D(span["lower_m"])
        witness=[D(net["witness_elevations_m"][a]) for a in names]
        assert all(abs(w-metres(n))<=D(".0005") for w,n in zip(witness,nom))
        assert all(abs(witness[j]-witness[i]-metres(c))<=D(".0001") for (i,j),c in zip(edges,centers))
        print(shifts,"feasible exact rise",span["lower_m"],span["upper_m"])
        feasible+=1
    else:
        cyc=net["cycle"]
        assert all(e["end"]==cyc[(k+1)%len(cyc)]["start"] for k,e in enumerate(cyc))
        assert sum(D(e["upper_m"]) for e in cyc)==-D(net["gap_m"])<0
        print(shifts,"infeasible, cycle gap",net["gap_m"])
        conflicts+=1
print("Enumerated independent cases",len(cases),"feasible",feasible,"infeasible",conflicts)
cli("pier.py","reopen","evidence/observed-report.json",rc=0,details=False)
