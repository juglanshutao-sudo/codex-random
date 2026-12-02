"""Run the batch's independent project test commands from their own directories."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import tempfile
import shutil
import time

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
PYTHON = [sys.executable, "-B"]
DISCOVER = [*PYTHON, "-m", "unittest", "discover", "-s", "tests", "-v"]
DEFAULT = [*PYTHON, "-m", "unittest", "-v"]
SUITES = {
    "P01": [DEFAULT], "P02": [DEFAULT], "P03": [[*PYTHON, "reproduce.py"]],
    "P04": [DISCOVER], "P05": [DISCOVER],
    "P06": [[*PYTHON, "checks/test_mosaic.py"]], "P07": [DISCOVER],
    "P08": [[*PYTHON, "checks/test_atlas.py"]],
    "P09": [["node", "tests/engine.test.js"]], "P10": [[*DEFAULT, "tests"]],
    "P11": [DEFAULT], "P12": [DISCOVER], "P13": [DISCOVER], "P14": [DEFAULT],
    "P15": [DISCOVER], "P16": [DEFAULT],
}


def verify_source(slot, browser, scratch):
    matches = list((ROOT / "projects").glob(f"*--7cd83307--{slot.lower()}"))
    if len(matches) != 1:
        raise ValueError(f"{slot} expected exactly one source directory, found {matches}")
    project = matches[0]
    source = project
    project = Path(scratch) / source.name
    shutil.copytree(source, project, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    commands = list(SUITES[slot])
    if browser and slot == "P09":
        commands.append([*PYTHON, "tests/browser.py"])
    runs = []
    for cmd in commands:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        started = time.monotonic()
        proc = subprocess.run(cmd, cwd=project, env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = proc.stdout.rstrip()
        valid = proc.returncode == 0 and not re.search(r"^Ran 0 tests\b", output, re.M)
        runs.append({"command": ["python3" if x == sys.executable else x for x in cmd],
                     "returncode": proc.returncode, "passed": valid,
                     "seconds": round(time.monotonic() - started, 3),
                     "output": output})
    return {"slot": slot, "project": project.name, "runs": runs}


def verify(slot, browser):
    with tempfile.TemporaryDirectory(prefix=f"lab-{slot}-") as scratch:
        return verify_source(slot, browser, scratch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="Defaults to all 16 slots")
    parser.add_argument("--browser", action="store_true", help="Also run P09 Chromium flow")
    parser.add_argument("--json", type=Path, help="Optional path for complete test output")
    args = parser.parse_args()
    slots = args.slots or list(SUITES)
    if set(slots) - SUITES.keys():
        parser.error("Unknown project slot")
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda slot: verify(slot, args.browser), slots))
    if args.json:
        args.json.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    for result in results:
        for run in result["runs"]:
            print(result["slot"], "PASS" if run["passed"] else "FAIL", *run["command"])
            if not run["passed"]:
                print(run["output"])
    return int(any(not run["passed"] for r in results for run in r["runs"]))


if __name__ == "__main__":
    raise SystemExit(main())
