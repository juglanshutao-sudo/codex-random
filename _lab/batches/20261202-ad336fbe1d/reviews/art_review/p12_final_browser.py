"""Repeat frozen release verifier in an isolated copy, preserving worktree and old readings."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
h=Path(__file__).resolve().parent
repo=h.parents[4];p='crease-choir--ad33--p12'
archive=subprocess.check_output(['git','-C',repo,'archive','4fcde593','--',p])
with tempfile.TemporaryDirectory() as temp:
    with tarfile.open(fileobj=io.BytesIO(archive)) as files: files.extractall(temp,filter='data')
    folder=Path(temp)/p
    proc=subprocess.run([sys.executable,'-B','verify.py'],cwd=folder,capture_output=True,text=True)
    detail=json.loads((folder/'evidence/verification.json').read_text()) if proc.returncode==0 else {}
    print(json.dumps({'exit':proc.returncode,'stdout':proc.stdout,'stderr':proc.stderr,'records':detail},ensure_ascii=False,indent=2))
    sys.exit(proc.returncode)
