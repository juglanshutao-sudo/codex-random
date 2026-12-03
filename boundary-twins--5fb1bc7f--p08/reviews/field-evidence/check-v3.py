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
import copy,xml.etree.ElementTree as ET
src=root/"examples/rp1810-02.geometry.gbxml"
ns={"g":"http://www.gbxml.org/schema"}
def make_case(spans,name):
    tree=ET.parse(src)
    campus=tree.find("g:Campus",ns)
    wall=campus.find('g:Surface[@id="aim0194"]',ns)
    orig=copy.deepcopy(wall)
    for i,(low,high) in enumerate(spans):
        clone=wall if i==0 else copy.deepcopy(orig)
        if i: clone.set("id","extra-"+str(i));campus.append(clone)
        loop=clone.find("g:PlanarGeometry/g:PolyLoop",ns)
        xs=[float(p[0].text) for p in loop]
        assert max(xs)>min(xs)
        for p,x in zip(loop,xs):
            t=(x-min(xs))/(max(xs)-min(xs))
            p[0].text=str(min(xs)+(max(xs)-min(xs))*(low+t*(high-low)))
        if i%2: loop[:]=reversed(loop[:])
    case=tmp/(name+".gbxml");tree.write(case);return case
area=(10*.3048)**2
for name, spans, raw,unique,pairs in [
    ("triple",[(0,.6),(.2,.8),(.4,1)],1.8,1,3),
    ("seams",[(0,.25),(.25,.75),(.75,1)],1,1,0),
    ("nested",[(0,1),(.25,.75),(.25,.75)],2,1,3)]:
    case=make_case(spans,name)
    rpt=tmp/(name+".json");cs=tmp/(name+".csv")
    cli("twins.py","scan",case,"--surface","aim0194","--json",rpt,"--csv",cs,rc=0,details=False)
    d=obj(rpt);info=d["exchange_area"]
    print(name,info,"pairs",[(p["kind"],round(p["repeated_m2"],8)) for p in d["exchange_overlaps"]])
    for k,v in [("raw_m2",raw),("unique_m2",unique),("repeated_m2",raw-unique)]:
        assert abs(info[k]-area*v)<1e-8
    assert info["pair_count"]==pairs
    cli("twins.py","show",rpt,"--surface","aim0194",rc=0,details=False)
cli("twins.py","show","evidence/baseline.json","--surface","aim0194",rc=0,details=False)
