"""Run each project's published verification in a fresh copy of its directory."""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def discover():
    projects = {}
    for path in ROOT.glob("*--7ab368--p*/project.json"):
        record = json.loads(path.read_text())
        slot = record["project_id"].rsplit("-", 1)[-1]
        if record.get("batch_id") != BATCH.name or slot in projects:
            raise ValueError(f"Project identity mismatch at {path}")
        projects[slot] = (path.parent, record)
    expected = {f"P{number:02}" for number in range(1, 17)}
    if set(projects) != expected:
        raise ValueError(f"Expected sixteen unique slots, found {sorted(projects)}")
    return projects


def verify(project):
    folder, record = project
    command = record.get("verify")
    if not isinstance(command, str) or not command.strip():
        return 2, "No verification command in project.json"
    with tempfile.TemporaryDirectory(prefix=folder.name+"-") as temp:
        working = Path(temp)/folder.name
        ignore = shutil.ignore_patterns("__pycache__", ".pytest_cache", "node_modules", ".git")
        shutil.copytree(folder, working, ignore=ignore)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", OPENBLAS_NUM_THREADS="1",
                   MKL_NUM_THREADS="1", OMP_NUM_THREADS="1")
        try:
            run = subprocess.run(["/bin/sh", "-c", command], cwd=working, env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        except OSError as error:
            return 2, str(error)
    return run.returncode, run.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="e.g. P01 P05 (default: all)")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--logs", type=Path, help="write one raw verification log per slot")
    args = parser.parse_args()
    projects = discover()
    slots = sorted(set(args.slots or projects))
    if args.jobs < 1 or args.jobs > 16 or set(slots)-projects.keys():
        parser.error("jobs must be 1..16 and slots must be P01..P16")
    if args.list:
        for slot in slots:
            print(slot, projects[slot][0].name, projects[slot][1].get("verify", "pending"))
        return 0
    if args.logs:
        args.logs.mkdir(parents=True, exist_ok=True)
    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as executor:
        for slot, (code, output) in zip(slots, executor.map(verify,(projects[s] for s in slots))):
            print(f"{slot}  exit={code}  {projects[slot][1]['title']}", flush=True)
            if args.logs:
                (args.logs/(slot+".txt")).write_text(output)
            if code:
                failures += 1
                print(output, file=sys.stderr)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
