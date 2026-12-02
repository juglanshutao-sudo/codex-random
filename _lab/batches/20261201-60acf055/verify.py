"""Run the batch's offline mechanism checks from any complete repository checkout."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
SLOTS = {p["slot"]: p["project_path"] for p in json.loads((BATCH / "proposals.json").read_text())["selected"]}


def checks(slot):
    python = [sys.executable, "-B"]
    unittest = python + ["-m", "unittest"]
    if slot == "P04":
        return [unittest + ["discover", "-s", "validation", "-q"]]
    if slot in {"P05", "P06", "P07", "P15", "P16"}:
        return [unittest + ["discover", "-s", "tests", "-q"]]
    if slot == "P09":
        return [["node", "src/check.cjs"]]
    if slot == "P10":
        return [python + ["verify.py"]]
    if slot == "P13":
        return [python + ["checks/check.py"]]
    if slot == "P14":
        return [unittest + ["-q"], python + ["oracle.py"]]
    return [unittest + ["-q"]]


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("slots", nargs="*", help="e.g. P01 P05; omit to run all 16")
    slots = args.parse_args().slots or list(SLOTS)
    unknown = set(slots) - SLOTS.keys()
    if unknown:
        args.error("unknown slot(s): " + ", ".join(sorted(unknown)))
    failed = []
    for slot in slots:
        directory = ROOT / SLOTS[slot]
        for command in checks(slot):
            print(f"[{slot}] {' '.join(command)}", flush=True)
            if subprocess.run(command, cwd=directory).returncode:
                failed.append(slot)
                break
    if failed:
        raise SystemExit("Failed: " + ", ".join(failed))
    print(f"{len(slots)} project suites passed")


if __name__ == "__main__":
    main()
