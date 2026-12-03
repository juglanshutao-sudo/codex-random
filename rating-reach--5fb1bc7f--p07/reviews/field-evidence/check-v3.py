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
import math, shutil
e=root/"examples/logan"
model=tmp/"case";shutil.copytree(e,model)
out=tmp/"rates.json"
def compare(dest,rc): return cli("rating_reach.py","compare",model/"expanded.json",model/"base.json","2026-09-08T22:41:02Z",dest,rc=rc)
compare(out,0)
rep=obj(out)
# Independent calculation from the four published rating knots and parsed exsa grid.
def rdb(path):
    ls=[r for r in Path(path).read_text().splitlines() if r and not r.startswith("#")]
    return [dict(zip(ls[0].split("\t"),r.split("\t"))) for r in ls[2:]]
base=[(float(r["INDEP"]),float(r["DEP"])) for r in rdb(model/"USGS.10109000.base.rdb")]
exsa=rdb(model/"USGS.10109000.exsa.rdb")
observed=[]
for modelrow,raw in zip(rep["rows"],exsa,strict=True):
    x=float(raw["INDEP"])
    q=float(raw["DEP"])
    shift=max(-.10,min(0, (x-4.50)/15))
    h=x+shift
    for (a,u),(b,v) in zip(base,base[1:]):
        if a-1e-12<=h<=b+1e-12: break
    exponent=math.log(v/u)/math.log((b-1.2)/(a-1.2))
    calc=u*((h-1.2)/(a-1.2))**exponent
    observed.append((abs(calc-q),x,calc-q))
    assert abs(float(modelrow["base_minus_exsa_cfs"])-(calc-q))<1e-10
peak=max(observed)
print("Independent check count, independent max (abs, ft, signed):",len(observed),peak)
assert len(rep["rows"])==406 and abs(peak[1]-float(rep["summary"]["max_absolute"]["stage_ft"]))<.000001
cli("rating_reach.py","csv",out,tmp/"rates.csv",rc=0)
assert len(records(tmp/"rates.csv"))==406
path=model/"USGS.10109000.exsa.rdb"
original=path.read_text()
line=next(i for i in original.splitlines() if i.startswith("2.41\t"))
new=line.replace("64.23","64.48")
assert new!=line
path.write_text(original.replace(line,new))
compare(tmp/"edited.json",0)
p=obj(tmp/"edited.json")["summary"]["max_absolute"]
assert float(p["stage_ft"])==2.41
print("Injected +0.25 cfs into only 2.41 ft, signed peak",p)
path.write_text(original)
m=obj(model/"base.json")
m["periods"][0]["rating_shift"]=[["2.40","-0.10"],["2.45","-0.10"]]
put(model/"base.json",m)
compare(tmp/"limited.json",0)
s=obj(tmp/"limited.json")["summary"]
print("Shared range reduced",s["common_node_ranges"],"outside",s["outside_nodes"])
assert s["matched_nodes"]==6 and s["outside_nodes"]==400
path.write_text(original.replace("RETRIEVED: 2026-10-14","RETRIEVED: 2026-10-13"))
old=out.read_bytes();compare(out,2);assert out.read_bytes()==old
