"""Replay the registered study and compare all deterministic output fields."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import grid_report

ROOT = Path(__file__).resolve().parent


def values(path):
    with path.open() as f:
        return [{k:v for k,v in row.items() if not k.endswith("_ns")} for row in csv.DictReader(f)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grid", action="store_true", help="replay the independent-seed nine-point grid")
    args = parser.parse_args()
    baseline = ROOT / "evidence" / ("crossover-grid" if args.grid else "main")
    plan = json.loads((ROOT/"docs/grid-plan.json").read_text())
    flags = []
    if args.grid:
        flags = ["--dim", str(plan["dimension"]), "--rank", str(plan["rank"]),
                 "--budget", str(plan["budget"]), "--orientation", plan["orientation"],
                 "--seed", str(plan["seed"]), "--trials", str(plan["trials"]),
                 "--bootstrap", str(plan["bootstrap_draws"]), "--spikes", *map(str, plan["spikes"])]
    # A system temp directory allows verification against a read-only checkout.
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "replay"
        subprocess.run([sys.executable, str(ROOT/"run.py"), "--out", str(output), *flags], check=True)
        original, current = values(baseline/"trials.csv"), values(output/"trials.csv")
        if original != current:
            sys.exit("replay mismatch in deterministic CSV fields")
        a, b = [json.loads((where/"summary.json").read_text()) for where in (baseline, output)]
        def deterministic(summary):
            return [{k:v for k,v in row.items() if not k.endswith("_us")} for row in summary["results"]]
        if a["decision"] != b["decision"] or deterministic(a) != deterministic(b):
            sys.exit("replay mismatch in error, intervals, or decisions")
        if a["protocol"] != b["protocol"] or a["configuration"] != b["configuration"]:
            sys.exit("protocol or configuration mismatch")
        if args.grid:
            expected = json.loads((baseline/"comparison.json").read_text())
            if grid_report.compare(b, plan) != expected:
                sys.exit("grid classification differs")
        print(f"Matched {len(original)} rows, {len(a['results'])} summaries and endpoint decisions (timings excluded).")


if __name__ == "__main__":
    main()
