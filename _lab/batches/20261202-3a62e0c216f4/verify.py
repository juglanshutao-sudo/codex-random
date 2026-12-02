"""Run the recorded acceptance commands in disposable project copies."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check_project(slot, directory, commands, results):
    with tempfile.TemporaryDirectory(prefix=f"{slot.lower()}-verification-") as work:
        project = Path(work) / directory.name
        shutil.copytree(directory, project, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc"))
        scratch = Path(work) / "scratch"
        scratch.mkdir()
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(scratch))
        for command in commands:
            args = [arg.replace("{scratch}", str(scratch)) for arg in command]
            if args[0] == "{python}":
                args[0] = sys.executable
            start = time.monotonic()
            try:
                result = subprocess.run(args, cwd=project, env=env, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, text=True, errors="replace")
                code, output = result.returncode, result.stdout
            except OSError as error:
                code, output = 127, str(error)
            results.append(dict(slot=slot, command=command, exit=code,
                                seconds=round(time.monotonic() - start, 2), output=output))
            print(f"{slot}  exit {code}  {' '.join(command)}", flush=True)
            if code:
                print(output[-2800:], file=sys.stderr)
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="P01 to P16, default all")
    parser.add_argument("--log", type=Path, help="optional JSON with full command output")
    args = parser.parse_args()
    manifest = json.loads((HERE / "checks.json").read_text(encoding="utf-8"))
    slots = [slot.upper() for slot in args.slots] or sorted(manifest)
    results = []
    for slot in slots:
        if slot not in manifest:
            parser.error(f"No recorded check for {slot}")
        folder, = ROOT.glob(f"*--3a62--{slot.lower()}")
        check_project(slot, folder, manifest[slot], results)
    if args.log:
        args.log.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return int(any(item["exit"] for item in results))


if __name__ == "__main__":
    raise SystemExit(main())
