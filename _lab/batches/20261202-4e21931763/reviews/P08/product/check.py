"""Usage: python check.py <frozen project> <folder with OMEGA entries.pdf and start.pdf>."""
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

p, refs = map(Path,sys.argv[1:])
p=p.resolve()
def read_rows(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))
def pdftext(path,*args):
    return subprocess.check_output(["pdftotext","-layout",*args,path,"-"],text=True)
def cli(*args):
    return subprocess.run([sys.executable,"-B",str(p/"lane_draw.py"),*args],capture_output=True,text=True)
def book(path):
    return json.loads(path.read_text())
entries, start=refs/"entries.pdf",refs/"start.pdf"
for path,digest in ((entries,"6ff2a57fd7014e898c391e6d81cbef30c555fc5734b56dc957648c1c7b15da4a"),(start,"d58c79a5d721b83b8fe8a08b3714f7ed8b9e84340ebb1b1efac264da4ebc30e3")):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
e=pdftext(entries,"-f","66","-l","67")
official=pdftext(start)
source=read_rows(p/"data/singapore.csv")
assert "Number of entries: 84" in e and len(source)==84
heats=re.split(r"Heat (\d+) of 9 \(\d+:\d+\)",official)
actual={}
for i in range(1,len(heats),2):
    for line in heats[i+1].splitlines():
        m=re.match(r"^\s*(\d)\s+(.+?)\s{2,}([A-Z]{3})\s+\d{1,2} [A-Z]{3} \d{4}(?:\s+([\d:.]+))?\s*$",line)
        if m:
            lane,name,nat,time=m.groups()
            actual[(name,nat)]=(int(heats[i]),int(lane),time or "NT")
assert len(actual)==84
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    r,s,z=t/"r.json",t/"s.json",t/"z.json"
    args=["--event","Event23","--session","SGP2025","--lanes","10","--distance","100","--rules","WA-2025-06","--seed","independent-20261202"]
    assert cli("freeze",p/"data/singapore.csv",r,*args).returncode==0
    assert cli("export",r,t/"out").returncode==0
    trace=read_rows(t/"out/trace.csv")
    assert len(trace)==84
    known,nt_expected,nt_drawn=0,set(),set()
    for a in trace:
        name,nat,time=a["name"],a["club"],a["time"]
        pos=(int(a["heat"]),int(a["lane"]))
        # Exact name/association and entry-time observation in the original entries report.
        entry_line=next(line for line in e.splitlines() if re.match(r"^\s*"+re.escape(name)+r"\s{2,}"+nat+r"\s+",line))
        signed=re.search(r"(\d+:\d\d\.\d\d|\d+\.\d\d)\s*$",entry_line)
        assert (signed[1] if signed else "NT")==time
        h,l,official_time=actual[name,nat]
        assert official_time==time
        if time=="NT":
            nt_expected.add((h,l));nt_drawn.add(pos)
        else:
            assert pos==(h,l)
            known+=1
    assert known==72 and nt_drawn==nt_expected and len(nt_drawn)==12
    print("84 entries checked in original OMEGA entry PDF. 72 individual positions plus 12 NT position-set checked in separate official start PDF; 9 heats.")
    assert cli("scratch",r,s,"S001","S002").returncode==0
    assert cli("export",s,t/"scratch").returncode==0
    original,withdrawn,replacements=book(r),book(s),None
    assert withdrawn["book"]["slots"]==original["book"]["slots"]
    assert withdrawn["book"]["parent"]==original["sha256"]
    assert len(read_rows(t/"scratch/changes.csv"))==2
    assert cli("reseed",s,z).returncode==0
    replacements=book(z)
    assert replacements["book"]["lots"]==original["book"]["lots"]
    assert set(replacements["book"]["slots"])==set(original["book"]["slots"])-{"S001","S002"}
    assert replacements["book"]["parent"]==withdrawn["sha256"]
    print("R02 retains issued lanes and reports 2 withdrawals. R03 has 82 seats, same tie draws and valid predecessor link.")
    assert cli("scratch",s,t/"bad","S001").returncode==2 and not (t/"bad").exists()
    assert cli("freeze",p/"data/singapore.csv",t/"bad",*args,"--max-heats","8").returncode==2 and not (t/"bad").exists()
    assert cli("export",r,t/"out").returncode==2
    print("Repeat withdrawal, insufficient capacity, and repeated export to an existing target all rejected.")
