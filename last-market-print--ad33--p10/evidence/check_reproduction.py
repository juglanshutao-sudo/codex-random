"""Reprint from a new directory and compare every edition file byte-for-byte."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parents[1]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

with TemporaryDirectory(dir=root) as tmp:
    work=Path(tmp)
    cmd=[sys.executable,'-B',str(root/'print.py')]
    subprocess.run(cmd+['render','--out','new'],cwd=work,check=True,capture_output=True)
    subprocess.run(cmd+['verify','--out','new'],cwd=work,check=True,capture_output=True)
    expected=root/'edition'
    observed=work/'new'
    paths=sorted(p.relative_to(expected) for p in expected.rglob('*') if p.is_file())
    assert paths==sorted(p.relative_to(observed) for p in observed.rglob('*') if p.is_file())
    for p in paths: assert digest(expected/p)==digest(observed/p),str(p)
print(json.dumps({'matching_files':len(paths),'edition_sha256':{str(p):digest(expected/p) for p in paths}},indent=2))
