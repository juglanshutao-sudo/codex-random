"""Independent V1/V3 workspace probe. Pass the frozen project root."""
import csv
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
from collections import Counter
from decimal import Decimal
from pathlib import Path

root = Path(sys.argv[1]).resolve()
print("Python", platform.python_version())
def run(*args):
    p = subprocess.run([sys.executable, "-B", str(root/"recall.py"), *args], text=True, capture_output=True)
    print("exit", p.returncode, p.stdout.strip(), p.stderr.strip())
    assert p.returncode == 0
def table(path):
    with path.open(newline='', encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))
def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    case = root/"examples/u1488/case"
    run(case, t/"forward")
    run(case, t/"back", "--reverse")
    forward = table(t/"forward/ledger.csv")
    back = table(t/"back/ledger.csv")
    for a,b in zip(forward, back, strict=True):
        assert a["sample_id"] == b["sample_id"]
        for name in ("selected_cm","top_m","bottom_m","fraction"):
            assert a["old_"+name] == b["new_"+name] and a["new_"+name] == b["old_"+name]
        assert a["decision"] == {"lost":"gained","gained":"lost"}.get(b["decision"], b["decision"])
    manifest = json.loads((t/"forward/manifest.json").read_text())
    assert all(hashlib.sha256((case/k).read_bytes()).hexdigest()==v for k,v in manifest["inputs_sha256"].items())
    print("U1488 independent reverse/forward agree on every record;",len(forward),"records",Counter(r["decision"] for r in forward))
    c = t/"case"
    write(c/"case.json",json.dumps(dict(expedition="case",site="station",old="A",new="B",model="core_translation")))
    write(c/"sections.csv","hole,core,section,top_csf_m,length_cm\nA,1,1,0,150\n")
    write(c/"samples.csv","sample_id,hole,core,section,top_cm,bottom_cm\nwhole,A,1,1,0,125\nlast,A,1,1,100,100\nafter,A,1,1,100,120\n")
    for v in ["old","new"]:
        write(c/v/"offsets.csv","hole,core,offset_m\nA,1,0\n")
        write(c/v/"splice.csv","segment_id,hole,core,from_csf_m,to_csf_m\n1,A,1,0,1\n")
    run(c, t/"out")
    pieces = table(t/"out/pieces.csv")
    for r in pieces:
        print(r['sample_id'], r['from_cm'], r['to_cm'], r['old_status'],r['old_segments'])
    bad = [r["sample_id"] for r in pieces if Decimal(r['from_cm'])==100 and Decimal(r['to_cm'])>100 and r['old_status']!='outside']
    assert next(r for r in pieces if r['sample_id']=='last')['old_status']=='selected'
    print('positive-length pieces above final depth mislabeled:',bad)
    if "--strict" in sys.argv:
        assert not bad
