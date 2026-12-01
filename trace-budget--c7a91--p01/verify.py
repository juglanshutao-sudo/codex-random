"""Replay the registered study and compare all deterministic output fields."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def values(path):
    with path.open() as f:
        return [{k:v for k,v in row.items() if not k.endswith("_ns")} for row in csv.DictReader(f)]


def main():
    baseline = ROOT / "evidence/main"
    # A system temp directory allows verification against a read-only checkout.
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "replay"
        subprocess.run([sys.executable, str(ROOT/"run.py"), "--out", str(output)], check=True)
        original, current = values(baseline/"trials.csv"), values(output/"trials.csv")
        if original != current:
            sys.exit("replay mismatch in deterministic CSV fields")
        a, b = [json.loads((where/"summary.json").read_text()) for where in (baseline, output)]
        def deterministic(summary):
            return [{k:v for k,v in row.items() if not k.endswith("_us")} for row in summary["results"]]
        if a["decision"] != b["decision"] or deterministic(a) != deterministic(b):
            sys.exit("replay mismatch in error, intervals, or decisions")
        print(f"Matched {len(original)} rows, {len(a['results'])} summaries and endpoint decisions (timings excluded).")


if __name__ == "__main__":
    main()
