"""Run public entry points, compare all regenerated experiment files bytewise."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
subprocess.run([sys.executable,"-m","unittest","-v"], cwd=root, env=env, check=True)
with TemporaryDirectory() as temp:
    for kind, flags in (("study", []), ("demo", ["--n", "64"]), ("sensitivity", [])):
        target = Path(temp)/kind
        cmd = [sys.executable, "turnstile.py", "case" if kind=="demo" else kind, *flags, "--out", str(target)]
        subprocess.run(cmd, cwd=root, env=env, check=True, stdout=subprocess.DEVNULL)
        original = root/"evidence"/kind
        if {p.name for p in target.iterdir()} != {p.name for p in original.iterdir()}:
            raise SystemExit("unexpected set of files")
        for item in sorted(target.iterdir()):
            if item.read_bytes() != (original/item.name).read_bytes():
                raise SystemExit(f"mismatch: {kind}/{item.name}")
        print(f"{kind}: all output files match")

result = subprocess.check_output([sys.executable,"turnstile.py","census","--n","65535"],cwd=root,env=env)
if result != (root/"evidence"/"large-census.json").read_bytes():
    raise SystemExit("mismatch: large algebraic census")
print("large census: released JSON matches")
