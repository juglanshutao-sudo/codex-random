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
    for kind, flags in (("study", []), ("demo", ["--n", "64"])):
        target = Path(temp)/kind
        cmd = [sys.executable, "turnstile.py", "study" if kind=="study" else "case", *flags, "--out", str(target)]
        subprocess.run(cmd, cwd=root, env=env, check=True, stdout=subprocess.DEVNULL)
        original = root/"evidence"/kind
        if {p.name for p in target.iterdir()} != {p.name for p in original.iterdir()}:
            raise SystemExit("unexpected set of files")
        for item in sorted(target.iterdir()):
            if item.read_bytes() != (original/item.name).read_bytes():
                raise SystemExit(f"mismatch: {kind}/{item.name}")
        print(f"{kind}: all output files match")
