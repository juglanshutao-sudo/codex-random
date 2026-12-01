"""Run the sixteen projects' native regression suites from a full checkout."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def run(args):
    selected = set(args.slots)
    records = sorted((json.loads(p.read_text()) for p in ROOT.glob("*--33bd978d--p*/project.json")),
                     key=lambda r: r["slot"])
    known = {r["slot"] for r in records}
    if selected - known:
        raise ValueError("unknown project: " + ", ".join(sorted(selected - known)))
    for record in records:
        slot = record["slot"]
        if selected and slot not in selected:
            continue
        project = ROOT / record["project_path"]
        if slot == "P09":
            command = [args.node, "--test", "tests/check.mjs"]
        elif slot == "P14":
            command = [args.node, "--test", "tests/engine.test.mjs"]
        else:
            python = {"P07": args.calendar_python, "P13": args.gdal_python}.get(slot) or args.python
            command = [python, "-B", "-m", "unittest", "discover"]
            if (project / "tests").is_dir():
                command.extend(["-s", "tests"])
        print(f"\n[{slot}] {project.name}  {' '.join(command)}", flush=True)
        subprocess.run(command, cwd=project, check=True)
    print(f"Verified {len(selected or known)} project suites.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="optional slot names, e.g. P02 P11")
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--calendar-python", help="interpreter with the P07 requirements installed")
    parser.add_argument("--gdal-python", help="interpreter with GDAL and GEOS (P13)")
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    try:
        run(args)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")
