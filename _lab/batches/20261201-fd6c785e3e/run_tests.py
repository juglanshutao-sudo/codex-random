"""Run each project's published regression suite using the current Python environment."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", type=int, help="slot numbers (default 1 through 16)")
    args = parser.parse_args()
    results = []
    for slot in args.slots or range(1, 17):
        directory, = ROOT.glob(f"*--fd6--p{slot:02d}")
        if slot == 9:
            options = ["verify.py"]
        else:
            options = ["-m", "unittest", "discover", "-v"]
            if (directory / "tests").is_dir():
                options += ["-s", "tests"]
        start = time.monotonic()
        proc = subprocess.run([sys.executable, "-B", *options], cwd=directory,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        count = re.search(r"^Ran (\d+) tests? in", proc.stdout, re.MULTILINE)
        passed = proc.returncode == 0 and count is not None and int(count.group(1)) > 0
        if not passed:
            print(proc.stdout)
        results.append(passed)
        number = count.group(1) if count else "?"
        print(f"P{slot:02d} {'PASS' if passed else 'FAIL'}  {number} tests  "
              f"{time.monotonic()-start:.2f}s  {directory.name}", flush=True)
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
