"""Verify independent archive retrieval, changed source, wrong direction and tamper detection."""
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root=Path(sys.argv[1]).resolve()
def checksum(root):
    return {p.relative_to(root):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
def invoke(case,archive,*options,expected=0):
    p=subprocess.run([sys.executable,"-B",str(root/"recall.py"),str(case),str(archive),*options],text=True,capture_output=True)
    print("options",options,"rc",p.returncode, "err",p.stderr.strip())
    assert p.returncode==expected
    return p.stdout
with tempfile.TemporaryDirectory() as work:
    t=Path(work)
    c=t/"input"
    a=t/"archive"
    shutil.copytree(root/"examples/u1488/case",c)
    invoke(c,a)
    before=checksum(a)
    sample="U1488A-14H-3-113-115"
    row=json.loads(invoke(c,a,"--check","--sample",sample))
    with (a/"ledger.csv").open() as f: ledger=next(r for r in csv.DictReader(f) if r["sample_id"]==sample)
    with (a/"pieces.csv").open() as f: pieces=[r for r in csv.DictReader(f) if r["sample_id"]==sample]
    print("evidence lookup fields",list(row),"sample",sample,"decision",ledger["decision"],"pieces",len(pieces))
    assert ledger in row.values() and pieces in row.values() and ledger["decision"]=="lost" and len(pieces)>0
    invoke(c,a,"--check","--reverse",expected=2)
    invoke(c,a,"--check","--sample","absent",expected=2)
    assert checksum(a)==before
    p=c/"case.json"
    p.write_bytes(p.read_bytes()+b' ')
    invoke(c,a,"--check",expected=2)
    p.write_bytes(p.read_bytes()[:-1])
    p=a/"pieces.csv"
    raw=p.read_bytes()
    # Change one sample identifier while keeping valid CSV.
    p.write_bytes(raw.replace(sample.encode(),b'erroneous',1))
    changed=checksum(a)
    assert changed!=before
    invoke(c,a,"--check",expected=2)
    assert changed==checksum(a)
    print("verified read-only behavior on original and altered archive")
