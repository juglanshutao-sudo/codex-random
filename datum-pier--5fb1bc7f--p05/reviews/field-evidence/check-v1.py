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
import re, shutil
run("sha256sum", "-c", "evidence/sources.sha256", rc=0)
e = root/"examples"
raw_sheet = (e/"sources/9414290-sheet.html").read_text(encoding="cp1252")
visible = re.sub("<[^>]+>", "", raw_sheet)
marks = records(e/"sources/9414290-marks.csv")
for m in marks:
    assert re.search(re.escape(m["mark"]) + r"\s+" + re.escape(m["height_a"]) + r"\s+" + re.escape(m["height_b"])+r"\b", visible)
water = obj(e/"sources/9414290-hourly-20000101.json")
print("Source transcriptions:", len(marks), "records", water["metadata"]["id"], water["data"][0])
report = tmp/"audit.json"
cli("pier.py", "audit", e/"observed.json", "--save", report, rc=0)
cli("pier.py", "reopen", report, rc=0, details=False)
r = obj(report)
assert D(r["result"]["observations"][0]["output_m"]) == D(water["data"][0]["v"]) - D("1.595")
r["result"]["observations"][0]["output_m"] = "0"
put(tmp/"corrupt.json", r)
cli("pier.py","reopen",tmp/"corrupt.json",rc=1)
cli("pier.py","audit",e/"scope-errors.json",rc=2)
cli("pier.py","audit",e/"mdapi.json",rc=0,details=False)
original = obj(e/"mdapi.json")
original["reference"]["file"] = str(e/original["reference"]["file"])
original["marks"]["file"] = "marks.csv"
original["marks"]["source"] = "Independent synthetic precision test, 2 marks"
original["observations"] = obj(e/"observed.json")["observations"]
# MDAPI shared table difference 3.416 - 1.822 = 1.594 m.
header = (e/"sources/9414290-marks.csv").read_text().splitlines()[0]
trials = [("A","4.000","2.408"),("B","5.000","3.404")]
(tmp/"marks.csv").write_text(header+"\n"+"".join(
    f"9414290,1983-2001,m,{name},MLLW,{a},MHW,{b}\n" for name,a,b in trials))
put(tmp/"case.json", original)
p=cli("pier.py","audit",tmp/"case.json","--save",tmp/"counter.json")
est = [D(a)-D(b) for _,a,b in trials]
lo,hi=max(d-D(".001") for d in est), min(d+D(".001") for d in est)
print("Common feasible rise (max lower bound, min upper bound):", lo,hi,"empty =",lo>hi)
print("Audit return:",p.returncode)
