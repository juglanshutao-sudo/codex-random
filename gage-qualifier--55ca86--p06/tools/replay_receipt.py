#!/usr/bin/env python3
"""Recompute one exported coverage CSV with the file and parameters on its receipt."""
import argparse
import csv
import io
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
    if receipt.get("version") not in {2, 3}:
        raise ValueError("unsupported receipt version")
    original_name = receipt["source"]
    if Path(original_name).name != original_name or original_name in {"", ".", ".."}:
        raise ValueError("invalid receipt source name")
    with tempfile.TemporaryDirectory() as tmp:
        stored = Path(tmp) / "input" / original_name
        stored.parent.mkdir()
        stored.write_bytes(source)
        sources = Path(tmp) / "sources.json"
        scope = receipt.get("source_query")
        sources.write_text(json.dumps([dict(sha256=receipt["sha256"], source=scope["url"])] if scope else []))
        cmd = [sys.executable, str(ROOT / "gage.py"), "coverage", str(stored), "--sources", str(sources),
               "--start", receipt["start"], "--end", receipt["end_exclusive"], "--zone", receipt["zone"],
               "--minutes", str(receipt["cadence_minutes"]), "--phase-minutes", str(receipt["phase_minutes"]),
               "--report", receipt["report"]]
        for name, field in [("--anchor", "anchor_utc"), ("--approval", "approval"),
                            ("--schedule-evidence", "schedule_evidence")]:
            if receipt.get(field) is not None:
                cmd.extend([name, receipt[field]])
        for flag in receipt.get("qualifiers", []):
            cmd.extend(["--qualifier", flag])
        for key in receipt.get("expected_series", []):
            cmd.extend(["--expect-series", *key])
        result = subprocess.run(cmd, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode().strip())
    reproduced = json.loads(result.stderr)
    if reproduced["data_rows"] != receipt["data_rows"]:
        raise ValueError("replayed row count differs from receipt")
    output = result.stdout
    if receipt["version"] == 2 and receipt["report"] == "days":
        reader = csv.DictReader(io.StringIO(output.decode("utf-8")))
        old = [k for k in reader.fieldnames if k not in {"qualifying", "excluded_by_filter"}]
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=old, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(reader)
        output = stream.getvalue().encode("utf-8")
    if hashlib.sha256(output).hexdigest() != receipt["csv_sha256"]:
        raise ValueError("replayed CSV SHA-256 mismatch")
    print(f"Verified {receipt['data_rows']} data rows and CSV SHA-256 {receipt['csv_sha256']}", file=sys.stderr)
    sys.stdout.buffer.write(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        replay(json.loads(args.receipt.read_text()), args.snapshot)
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(2, f"receipt: {exc}\n")
