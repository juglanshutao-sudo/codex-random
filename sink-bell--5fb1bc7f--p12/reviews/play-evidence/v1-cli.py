"""Run from the frozen game root. Temporary copy only."""
from pathlib import Path
import tempfile
import subprocess
import hashlib
import shutil
def run(*args, expected=0):
    r=subprocess.run(["python3","-B","score.py",*args],capture_output=True,text=True)
    print("score.py",*args,"exit",r.returncode,(r.stdout+r.stderr).strip())
    assert r.returncode==expected
with tempfile.TemporaryDirectory(prefix="sink-review-") as temp:
    d=Path(temp);rules=d/"my-levels.json";tape=d/"tape.json";shutil.copy("levels.json",rules)
    run("counter","CB","--hint","--save",tape,"--levels",rules)
    run("--load",tape,"--hint","--levels",rules)
    old=hashlib.sha256(rules.read_bytes()).hexdigest()
    run("duet","A","--levels",rules,"--save",rules)
    print("level source changed",old!=hashlib.sha256(rules.read_bytes()).hexdigest())
    run("duet","AB","--levels",rules,expected=2)
