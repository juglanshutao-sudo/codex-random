"""Run the normal CLI on bundled public-domain tzdb snapshots."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent

def sample(zone):
    doc = json.loads((HERE / "examples/tzif-2026c.json").read_text())[zone]
    data = base64.b64decode(doc["base64"], validate=True)
    if hashlib.sha256(data).hexdigest() != doc["sha256"]:
        raise ValueError("fixture digest differs from manifest")
    return data

def main():
    cases = {"rollback": "Australia/Lord_Howe", "ambiguous": "Australia/Lord_Howe", "skipped": "Pacific/Apia",
             "missing": "Europe/London"}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("example", choices=cases, nargs="?", default="rollback")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        zone = cases[args.example]
        snapshot = Path(directory) / zone.replace("/", "_")
        snapshot.write_bytes(sample(zone))
        argv = [sys.executable, "-B", str(HERE / "lens.py"), "--tzif", str(snapshot),
                str(HERE / "examples" / (args.example + ".csv"))]
        if args.json:
            argv.append("--json")
        return subprocess.run(argv, check=False).returncode

if __name__ == "__main__":
    sys.exit(main())
