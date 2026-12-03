"""Masked, reopened, replayed custom pedigree and an altered copy."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
source=Path(__file__).resolve().parents[2]/'evidence'/'P05-source.ged'
def call(*args,code=0):
    p=subprocess.run([sys.executable,'kinparcel.py',*map(str,args)],capture_output=True,text=True)
    assert p.returncode==code,(p.stderr,code)
    return json.loads(p.stdout) if not code else p.stderr.strip()
with TemporaryDirectory() as tmp:
    share=Path(tmp)/'share'/'out.ged';audit=Path(tmp)/'audit'/'a.json'
    flags=['--seed','@REVIEWA@','--direction','descendants','--generations','5','--private','@REVIEWQ@','--mask-name','@REVIEWK@']
    pre=call('preview',source,*flags,'--explain')
    call('export',source,*flags,'--out',share,'--audit',audit);report=call('replay',source,'--share',share,'--audit',audit)
    assert report["audit_replayed"] and b"Violet" not in share.read_bytes() and b"Person I2" in share.read_bytes()
    per={r["person"]:r["reason"] for r in report["private_review"]["people"]}
    assert per["@REVIEWQ@"]=="explicit_private" and per["@REVIEWR@"]=="privacy_barrier" and per["@REVIEWS@"]=="restricted_person"
    print("masked share",report["reopen"]);print("local reasons",per)
    share.write_bytes(share.read_bytes().replace(b'Person I2',b'Renamed I2'))
    print("changed share exit 2",call('replay',source,'--share',share,'--audit',audit,code=2))
