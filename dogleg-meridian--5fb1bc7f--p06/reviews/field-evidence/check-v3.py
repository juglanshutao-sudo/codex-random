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
from math import isclose
arc=root/"evidence/field-archive.json"
controls=root/"examples/controls"
basis=controls/"volve-grid-frame.json"
dest=tmp/"res.csv"
def audit(file,limit,frame=basis,rc=0):
    return cli("dogleg.py","audit",arc,"--controls",file,"--control-frame",frame,"--limit",str(limit),"-o",dest,rc=rc)
p=obj(arc)["survey"]["frame"]["provenance"]
assert all(p[k] for k in ["rights_url","rights","source_record","source_url","attribution","fields"])
cli("dogleg.py","verify-source",arc,"examples/volve-f1.csv",rc=0)
copy=tmp/"different.csv";copy.write_bytes(Path("examples/volve-f1.csv").read_bytes()+b"\n")
cli("dogleg.py","verify-source",arc,copy,rc=2)
audit(controls/"volve-grid.csv",.00001)
r=records(dest)
print("Public max coordinate-vector discrepancy (m)",max(float(v["distance"]) for v in r))
audit(controls/"volve-east-shift.csv",.01,rc=3)
fail=[v for v in records(dest) if v["status"]=="exceeds"]
print("Injected east shift",[(v["control_id"],v["delta_east"],v["from_station"],v["to_station"]) for v in fail])
assert len(fail)==1 and fail[0]["md"]=="3580.5" and isclose(float(fail[0]["delta_east"]),.05,abs_tol=1e-6)
test=tmp/"control.csv"
test.write_text("control_id,md,north,east,tvd\nboundary,3499.9,3,4,3061.134053\n")
for lim,rc in [(5,0),(4.999999,3),(5.000001,0)]:
    audit(test,lim,rc=rc)
    v=records(dest)[0]
    print(lim,v["distance"],v["status"]);assert float(v["distance"])==5
before=dest.read_bytes()
tag=obj(basis);tag["length_unit"]="ft";put(tmp/"mixed.json",tag)
audit(test,5,tmp/"mixed.json",rc=2)
assert dest.read_bytes()==before
if len(sys.argv)>1:
    cli("dogleg.py","query",Path(sys.argv[1]),"3505",rc=0,details=False)
    cli("dogleg.py","audit",Path(sys.argv[1]),"--controls",test,"--control-frame",basis,"--limit","5","-o",dest,rc=2)
