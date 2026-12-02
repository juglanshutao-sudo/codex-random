"""Exercise the published commands from a fresh directory; capture actual hashes and timings."""
import csv
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
example = root / "examples/palmer"
config = example / "mapping.json"
sources = json.loads(config.read_text(encoding="utf-8"))["sources"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)

    def run(*args):
        subprocess.run([sys.executable, str(root / "sheet_provenance.py"), *args],
                       check=True, cwd=work, stdout=subprocess.DEVNULL)

    run("assemble", config, "observations.zip")
    run("verify", "observations.zip")
    run("export", "observations.zip", "measurements.csv")
    with (work / "measurements.csv").open(encoding="utf-8", newline="") as f:
        merged = list(csv.DictReader(f))
    print("Python", platform.python_version(), platform.system())
    print("Merged table", len(merged), "data rows", digest(work / "measurements.csv"))
    for s in sources:
        path = work / s["path"]
        run("restore", "observations.zip", s["id"], path)
        assert path.read_bytes() == (example / s["path"]).read_bytes()
        print(s["id"], sum(r["_source"] == s["id"] for r in merged),
              "rows", path.stat().st_size, "bytes", digest(path))
    print("ZIP bytes", (work / "observations.zip").stat().st_size)
    print("Upstream 2007–2009", digest(example / "upstream.csv"))
