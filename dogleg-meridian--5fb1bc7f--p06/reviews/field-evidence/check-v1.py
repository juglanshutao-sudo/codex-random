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
import math
from hashlib import sha256
survey = root/"examples/volve-f1.csv"
frame = root/"examples/volve-frame.json"
archive = tmp/"field.json"
export = tmp/"stations.csv"
cli("dogleg.py","stations",survey,"--frame",frame,"-o",export,rc=0)
cli("dogleg.py","save",survey,"--frame",frame,"-o",archive,rc=0)
for src,args,dest in [(survey,["--frame",frame],tmp/"original.csv"),(archive,[],tmp/"offline.csv")]:
    cli("dogleg.py","query",src,"3505","3580.5","3632","3505",*args,"-o",dest,rc=0)
assert (tmp/"original.csv").read_bytes() == (tmp/"offline.csv").read_bytes()
d=obj(archive)
assert sha256(survey.read_bytes()).hexdigest()==d["survey"]["source_sha256"]
survey_rows=records(export)
print("Five official rows, comparing tabulated true displacements rotated to grid axes")
official = [(3499.9,-94.071336,876.157458,3061.134053),(3540.5,-106.605088,883.598569,3099.027254),(3580.5,-118.888524,890.924248,3136.382977),(3620.3,-131.016743,898.287303,3173.568060),(3632,-134.573441,900.467869,3184.498981)]
rot=math.radians(301.73-300.781928)
for r,(md,e,n,z) in zip(survey_rows,official):
    dt_e,dt_n=e-official[0][1],n-official[0][2]
    grid_e=math.cos(rot)*dt_e+math.sin(rot)*dt_n
    grid_n=-math.sin(rot)*dt_e+math.cos(rot)*dt_n
    errors=(float(r["north"])-grid_n,float(r["east"])-grid_e,float(r["tvd"])-z)
    print(md, "delta north,east,tvd (m)",*[round(v,8) for v in errors])
    assert max(map(abs,errors))<.00001
before=(tmp/"original.csv").read_bytes()
cli("dogleg.py","query",archive,"3505","9999","-o",tmp/"original.csv",rc=2)
assert before==(tmp/"original.csv").read_bytes()
d["survey"]["stations"][1][2]+=1;put(tmp/"changed.json",d)
cli("dogleg.py","query",tmp/"changed.json","3505",rc=2)
for angle in ["180","179.9999999", "90"]:
    (tmp/"two.csv").write_text(f"md,inc_deg,azi_deg\n0,90,0\n100,90,{angle}\n")
    p=cli("dogleg.py","query",tmp/"two.csv","50","--frame",frame,rc=0 if angle=="90" else 2)
    if angle=="90":
        row=next(csv.DictReader(io.StringIO(p.stdout)))
        rad=200/math.pi
        assert abs(float(row["north"])-rad*math.sin(math.pi/4))<1e-8
        assert abs(float(row["east"])-rad*(1-math.cos(math.pi/4)))<1e-8
# Valid JSON string containing a CR, e.g. a copied field ticket note.
fr=obj(frame)
fr["name"]="Volve F-1\r末段五站"
put(tmp/"multiline.json",fr)
badcsv=tmp/"multiline.csv"
cli("dogleg.py","stations",survey,"--frame",tmp/"multiline.json","-o",badcsv,rc=0)
with badcsv.open(newline="") as src:
    result=list(csv.reader(src,strict=True))
print("CSV column counts (header followed by parsed records):", [len(row) for row in result])
print("Decoded records with exact source label:",sum(fr["name"] in row for row in result[1:]))
independent_archive = obj(archive)["survey"]
print("Standalone survey keys:", sorted(independent_archive), "frame keys:",sorted(independent_archive["frame"]))
print("Standalone source filename and digest:", independent_archive["source_file"],independent_archive["source_sha256"])
print("Standalone field archive carries a source URL:", "https://" in archive.read_text())
print("Standalone field archive credits Volve partners:", "Bayerngas" in archive.read_text() or "licence partners" in archive.read_text().lower())
