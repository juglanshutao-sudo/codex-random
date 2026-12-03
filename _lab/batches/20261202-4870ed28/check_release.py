"""Check the release payload and optionally run each selected project's documented demo."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def verify_files():
    records = (HERE / "SHA256SUMS").read_text().splitlines()
    failures = []
    for line in records:
        digest, name = line.split("  ", 1)
        path = ROOT / name
        if not path.is_file():
            failures.append(f"missing {name}")
            continue
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != digest:
            failures.append(f"changed {name}")
    if failures:
        raise ValueError("\n".join(failures))
    print(f"{len(records)} files match the release manifest.")


def demo(row):
    args = shlex.split(row["run"])
    executables = {"python": sys.executable, "python3": sys.executable, "node": "node"}
    if args[0] not in executables:
        raise ValueError(f"unsupported command: {args[0]}")
    args[0] = executables[args[0]]
    with tempfile.TemporaryDirectory(prefix="lab-release-") as tmp:
        work = Path(tmp) / row["path"]
        shutil.copytree(ROOT / row["path"], work, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        completed = subprocess.run(args, cwd=work, capture_output=True, timeout=120)
    if completed.returncode:
        raise RuntimeError(f"{row['slot']} exit {completed.returncode}\n"
                           + completed.stderr.decode(errors="replace")[-2200:])
    print(f"{row['slot']} {row['title']} | exit 0 | {len(completed.stdout)} bytes of output")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="run documented entry points in disposable copies")
    parser.add_argument("slots", nargs="*", help="optional slots such as P01 P12")
    args = parser.parse_args()
    rows = json.loads((HERE / "release.json").read_text())["projects"]
    unknown = set(args.slots) - {r["slot"] for r in rows}
    if unknown:
        parser.error(f"unknown slots {sorted(unknown)}")
    verify_files()
    if args.run:
        for row in rows:
            if not args.slots or row["slot"] in args.slots:
                demo(row)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        sys.exit(str(error))
