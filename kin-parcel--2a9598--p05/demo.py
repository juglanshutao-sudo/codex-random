"""Repeat the documented workflow in a new directory or in the given evidence dir."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
work = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else Path(tempfile.mkdtemp(prefix="kin-parcel-demo-"))
source = root / "examples/lantern-island.ged"
out, audit = work / "share/tree.ged", work / "private/audit.json"
options = ["--seed", "@LANTERN@", "--direction", "descendants", "--generations", "3", "--private", "@POCKET@", "--mask-name", "@DRIFT@"]
for args in [["preview", source, *options], ["export", source, *options, "--out", out, "--audit", audit],
             ["verify", out, "--audit", audit], ["replay", source, "--share", out, "--audit", audit], ["list", out]]:
    print(f"→ {args[0]}", flush=True)
    subprocess.run([sys.executable, str(root/"kinparcel.py"), *args], check=True)
print(f"亲属只接收 {out}")
