"""Run the projects' documented checks from their public directories."""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def verify(slot):
    brief = json.loads((BATCH / "briefs" / f"{slot}.json").read_text())
    directory = ROOT / brief["project_path"]
    metadata = json.loads((directory / "project.json").read_text())
    output = []
    for arguments in metadata["checks"]:
        command = [sys.executable, "-B", *arguments]
        result = subprocess.run(command, cwd=directory, capture_output=True, text=True,
                                env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        output.append(dict(command=["python3", "-B", *arguments], exit_code=result.returncode,
                           stdout=result.stdout, stderr=result.stderr))
    return dict(slot=slot, path=brief["project_path"], checks=output,
                passed=all(row["exit_code"] == 0 for row in output) and bool(output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="P01 … P16, default all")
    parser.add_argument("--log", type=Path, help="write full JSON with captured output")
    parser.add_argument("--jobs", type=int, default=2, choices=range(1, 9))
    args = parser.parse_args()
    slots = args.slots or [f"P{n:02}" for n in range(1, 17)]
    if any(slot not in {f"P{n:02}" for n in range(1, 17)} for slot in slots):
        parser.error("valid project slots are P01 through P16")
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(verify, slots))
    for row in rows:
        print(row["slot"], "PASS" if row["passed"] else "FAIL", row["path"])
        if not row["passed"]:
            for check in row["checks"]:
                if check["exit_code"]:
                    print(check["stdout"], check["stderr"], file=sys.stderr)
    if args.log:
        args.log.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
    return int(any(not row["passed"] for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
