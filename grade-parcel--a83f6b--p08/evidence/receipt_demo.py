"""Re-open a delivery, then demonstrate three distinct receiver diagnostics."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "examples/shots.csv"
CCC = ROOT / "examples/night-train.ccc"


def check(label, expected_exit, *args):
    result = subprocess.run([sys.executable, str(ROOT / "grade_parcel.py"), "verify", *map(str, args)],
                            capture_output=True, text=True)
    print(f"{label} [{result.returncode}]: {(result.stdout or result.stderr).strip()}")
    assert result.returncode == expected_exit


with tempfile.TemporaryDirectory() as tmp:
    parcel = Path(tmp) / "received"
    shutil.copytree(ROOT / "examples/parcel", parcel)
    check("Delivered", 0, parcel, "--sources", CSV, CCC)
    cool = parcel / "NT_034B.cc"
    prior = cool.read_bytes()
    cool.write_bytes((parcel / "NT_021A.cc").read_bytes())
    check("Cross-shot swap", 1, parcel)
    cool.write_bytes(prior.replace(b"match wide shot", b"revised note"))
    check("Edited metadata", 1, parcel)
    cool.write_bytes(prior)
    manifest = parcel / "manifest.json"
    data = json.loads(manifest.read_bytes())
    data["assignments"].reverse()
    manifest.write_text(json.dumps(data))
    check("Internally consistent reordering", 0, parcel)
    check("Reordering versus original cut", 1, parcel, "--sources", CSV, CCC)
