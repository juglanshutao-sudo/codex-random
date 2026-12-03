"""Replay batch acceptance commands on disposable copies of each selected project."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]

def replay(item):
    slot, path, commands = item
    results = []
    with tempfile.TemporaryDirectory(prefix=f"lab-{slot}-") as tmp:
        work = Path(tmp)
        copy = work / path.name
        shutil.copytree(path, copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", MPLCONFIGDIR=tmp, OPENBLAS_NUM_THREADS="1")
        for template in commands:
            args = [a.replace("{temp}", tmp) for a in template]
            if args[0] == "python":
                args[0] = sys.executable
            start = time.monotonic()
            try:
                cmd = subprocess.run(args, cwd=copy, env=env, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, timeout=300, check=False)
                output = cmd.stdout.decode(errors="replace").replace(tmp, "{temp}")
                code = cmd.returncode
            except (OSError, subprocess.TimeoutExpired) as exc:
                code, output = None, str(exc).replace(tmp, "{temp}")
            results.append(dict(command=template, exit_code=code,
                                seconds=round(time.monotonic()-start, 3), output=output))
            if code != 0:
                break
    return slot, results

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="P01 to P16; default all")
    parser.add_argument("--json", type=Path, help="save commands, output and exit codes")
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args()
    checks = json.loads((BATCH / "checks.json").read_text())
    paths = {}
    for meta in ROOT.glob("*--0c9c--p*/project.json"):
        info = json.loads(meta.read_text())
        if info.get("batch_id") == BATCH.name:
            paths[info["slot"]] = meta.parent
    jobs = []
    for slot in args.slots or sorted(checks):
        if slot not in checks or slot not in paths:
            parser.error(f"slot {slot} is unknown or missing")
        jobs.append((slot, paths[slot], checks[slot]))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        report = dict(pool.map(replay, jobs))
    if args.json:
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    success = True
    for slot, rows in report.items():
        passed = len(rows) == len(checks[slot]) and all(r["exit_code"] == 0 for r in rows)
        success = success and passed
        print(f"{slot}  {'PASS' if passed else 'FAIL'}  {len(rows)} commands")
        if not passed:
            print(rows[-1]["output"], file=sys.stderr)
    return int(not success)

if __name__ == "__main__":
    raise SystemExit(main())
