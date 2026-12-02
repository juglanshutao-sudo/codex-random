import csv, gzip, hashlib, json, subprocess, sys
from pathlib import Path
root=Path(sys.argv[1]); out=Path(sys.argv[2])
out.mkdir(exist_ok=True)
def report(path,name,*args):
    p=subprocess.run([sys.executable,"-B",str(root/"epoch_ribbon.py"),str(path),"--out",str(out/name),*args],text=True,capture_output=True)
    print(name,p.returncode,p.stdout.strip(),p.stderr.strip(),sep="\n")
    return p
def rows(name,file):
    with (out/name/file).open() as f: return list(csv.DictReader(f))
training=root/"examples/training.rnx"
real=next((root/"examples").glob("*.gz"))
assert report(real,"ceda","--start","2018-07-29T00:00:00","--end","2018-07-29T23:59:45").returncode==0
with gzip.open(real,"rt") as f:
    obs={int(t.split()[4])*3600+int(t.split()[5])*60+int(t.split()[6].split('.')[0]) for t in f if t.startswith(">") and int(t[31])<2 and int(t[32:35])}
def seconds_in_day(t): return 3600*int(t[11:13])+60*int(t[14:16])+int(t[17:19])
missing={t for r in rows("ceda","gaps.csv") for t in range(seconds_in_day(r["first_slot"]),seconds_in_day(r["last_slot"])+1,15)}
assert missing==set(range(0,86400,15))-obs
assert report(training,"exercise","--start","2026-12-01T00:00:00","--end","2026-12-01T00:00:10","--tolerance","0.002").returncode==0
print("training gap runs",[(x["first_slot"],x["last_slot"]) for x in rows("exercise","gaps.csv")])
record=training.read_text().splitlines()
header=record[:14]
new=header+record[14:16]+[">                              3  1",f"{'SECOND-STATION':60}MARKER NAME",record[14].replace("1.0000000","2.0000000"),record[15]]
multi=out/"two-stations.rnx"; multi.write_text("\n".join(new)+"\n")
report(multi,"multi")
ms=out/"multi/summary.json"
if ms.exists():
    info=json.loads(ms.read_text())
    print("multi metadata", {k:info[k] for k in ("marker","notices","nonempty_observations")})
else:
    print("multi refused; inspect diagnostic above")
truncated=out/"broken.gz"; truncated.write_bytes(real.read_bytes()[:-8])
assert report(truncated,"broken").returncode==2 and not (out/"broken").exists()
hashes=[hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((out/"exercise").iterdir())]
assert report(training,"exercise").returncode==2
assert hashes==[hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((out/"exercise").iterdir())]
print("gap oracle",len(obs),len(missing),"CedaMissingGaps",len(rows("ceda","gaps.csv")),"preservation ok")
