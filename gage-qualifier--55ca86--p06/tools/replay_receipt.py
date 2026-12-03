#!/usr/bin/env python3
"""Recompute one exported coverage CSV with the file and parameters on its receipt."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def replay(receipt, snapshot):
    source = snapshot.read_bytes()
    if hashlib.sha256(source).hexdigest() != receipt["sha256"]:
        raise ValueError("source SHA-256 mismatch")
    with tempfile.TemporaryDirectory() as tmp:
        sources = Path(tmp) / "sources.json"
        scope = receipt.get("source_query")
        sources.write_text(json.dumps([dict(sha256=receipt["sha256"], source=scope["url"])] if scope else []))
        cmd = [sys.executable, str(ROOT / "gage.py"), "coverage", str(snapshot), "--sources", str(sources),
               "--start", receipt["start"], "--end", receipt["end_exclusive"], "--zone", receipt["zone"],
               "--minutes", str(receipt["cadence_minutes"]), "--phase-minutes", str(receipt["phase_minutes"]),
               "--report", receipt["report"]]
        result = subprocess.run(cmd, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode().strip())
    if hashlib.sha256(result.stdout).hexdigest() != receipt["csv_sha256"]:
        raise ValueError("replayed CSV SHA-256 mismatch")
    print(f"Verified {receipt['data_rows']} data rows and CSV SHA-256 {receipt['csv_sha256']}", file=sys.stderr)
    sys.stdout.buffer.write(result.stdout)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        replay(json.loads(args.receipt.read_text()), args.snapshot)
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(2, f"receipt: {exc}\n")
