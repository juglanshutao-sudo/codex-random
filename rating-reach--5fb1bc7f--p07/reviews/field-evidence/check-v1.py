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
import shutil
case = root/"examples/logan"
manifest=case/"expanded.json"
visits=case/"visits.csv"
ledger=tmp/"rates.json"
features={f["id"]: f["properties"] for f in obj(case/"field-measurements.geojson")["features"]}
for visit in records(visits):
    href,qref=visit["source"].split()[-3::2]
    for key,ref,kind in [("stage_ft",href,"MeanGageHeight"),("measured_cfs",qref,"Discharge")]:
        source=features[ref]
        assert source["reading_type"]==kind and D(str(source["value"]))==D(visit[key])
        assert source["time"]==visit["time"] and source["field_visit_id"]==visit["id"]
print("Verified",len(features),"GeoJSON records;",len(records(visits)),"paired visits")
cli("rating_reach.py","run",manifest,visits,ledger,rc=0)
cli("rating_reach.py","verify",manifest,visits,ledger,rc=0)
table=tmp/"visits.csv"
cli("rating_reach.py","csv",ledger,table,rc=0)
sep=records(table)[1]
assert (D(sep["stage_ft"]),D(sep["measured_cfs"]),D(sep["predicted_cfs"]),D(sep["residual_cfs"]))==(D("2.41"),D("66.8"),D("64.23"),D("2.57"))
print("September U.S. field visit",sep["stage_ft"],sep["measured_cfs"],"exsa prediction",sep["predicted_cfs"],"residual",sep["residual_cfs"])
rdb=(case/"USGS.10109000.exsa.rdb").read_text()
print("Archived USGS row:",next(l for l in rdb.splitlines() if l.startswith("2.41\t")))
corrupt=obj(ledger)
corrupt["rows"][0]["predicted_cfs"]="1234"
put(tmp/"edited.json",corrupt)
cli("rating_reach.py","verify",manifest,visits,tmp/"edited.json",rc=2)
bench=root/"examples/bench"
benchout=tmp/"bench.json"
cli("rating_reach.py","run",bench/"periods.json",bench/"visits.csv",benchout,rc=0)
for row in obj(benchout)["rows"]:
    print(row["input"]["id"], row.get("period"),row.get("status"),row.get("reason",row.get("residual_cfs")))
# Swap only the RDB units/quantity descriptions for the independent and dependent axes.
model=tmp/"model"
shutil.copytree(bench,model)
base=model/"base.rdb"
txt=base.read_text()
txt=txt.replace('RATING_INDEP PARAMETER="Gage height (ft)"','RATING_INDEP PARAMETER="Discharge (ft^3/s)"')
txt=txt.replace('RATING_DEP PARAMETER="Discharge (ft^3/s)"','RATING_DEP PARAMETER="Gage height (ft)"')
base.write_text(txt)
print("Contradictory axes:",[l for l in txt.splitlines() if "RATING_INDEP" in l or "RATING_DEP" in l])
out=tmp/"bad-axes.json"
p=cli("rating_reach.py","run",model/"periods.json",model/"visits.csv",out)
if out.exists(): print("Incorrect-axis output:",obj(out)["counts"])
# UTC conversion underflows for this syntactically valid local timestamp.
src=list(csv.reader((bench/"visits.csv").open(newline="")))
src[1][2]="0001-01-01T00:00:00+01:00"
badvis=tmp/"bad-time.csv"
with badvis.open("w",newline="") as f: csv.writer(f).writerows(src)
badtime=tmp/"time-ledger.json"
p=cli("rating_reach.py","run",bench/"periods.json",badvis,badtime)
print("Mixed batch ledger exists:",badtime.exists())
