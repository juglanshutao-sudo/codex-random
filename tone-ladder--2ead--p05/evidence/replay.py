"""Regenerate the final exported jobs in isolation and compare each artifact."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
JOBS = (
    ("v3-example", ["examples/baseline.csv","--target","examples/target.csv","--reprint","examples/reprint.csv"]),
    ("v3-reference", ["examples/gracol/reference.csv"]),
)

def call(args):
    print("$", " ".join(map(str,args)), flush=True)
    subprocess.run(args,cwd=ROOT,check=True)

with tempfile.TemporaryDirectory() as temp:
    for job,args in JOBS:
        out=Path(temp)/job
        call([sys.executable, "tone.py", *args, "--out", out])
        call([sys.executable, "verify_lut.py", out])
        saved=ROOT/"evidence"/job
        assert sorted(p.name for p in out.iterdir()) == sorted(p.name for p in saved.iterdir())
        for p in out.iterdir():
            assert p.read_bytes() == (saved/p.name).read_bytes(), p
        print("Matched",len(list(out.iterdir())),"archived files.",flush=True)
    out=Path(temp)/"near"
    call([sys.executable,"tone.py","examples/baseline.csv","--target","examples/near-nodes.csv","--out",out])
    call([sys.executable,"verify_lut.py",out])
