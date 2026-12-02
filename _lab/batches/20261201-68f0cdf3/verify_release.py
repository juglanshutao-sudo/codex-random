"""Rerun each project's regression suite from its reviewed Git archive."""
import argparse
import hashlib
import io
import json
import os
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def suite(slot):
    if slot == "P11":
        return [["node", "tests/rules.cjs"], ["node", "tests/spike.cjs"]]
    command = [sys.executable, "-B", "-m", "unittest", "discover"]
    if slot in {"P05", "P07", "P08", "P16"}:
        command += ["-s", "tests"]
    return [command + ["-q"]]


def verify(record, commit):
    slot, directory = record["slot"], record["path"]
    # Metadata and review links can be written after the code has been examined.
    changes = git("diff", "--name-only", commit, "HEAD", "--", directory).decode().splitlines()
    allowed = {f"{directory}/project.json", f"{directory}/REVIEW.md"}
    documentation = json.loads((BATCH / "reference-updates.json").read_text()).get(slot, {})
    for path, revision in documentation.items():
        if Path(path).suffix != ".md" or not path.startswith(directory + "/"):
            raise ValueError(f"{slot} invalid documentation path: {path}")
        if hashlib.sha256(git("show", "HEAD:" + path)).hexdigest() != revision["sha256"]:
            raise ValueError(f"{slot} documentation differs from reviewed correction: {path}")
        allowed.add(path)
    if set(changes) - allowed:
        raise ValueError(f"{slot} reviewed code differs from checkout HEAD: {changes}")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with tarfile.open(fileobj=io.BytesIO(git("archive", commit, "--", directory))) as archive:
            archive.extractall(root, filter="data")
        project = root / directory
        runs = []
        for command in suite(slot):
            process = subprocess.run(command, cwd=project, text=True, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
                                                                   "MPLCONFIGDIR": str(root / "matplotlib")})
            output = process.stdout.strip()
            if process.returncode:
                raise RuntimeError(f"{slot} {command} exited {process.returncode}\n{output}")
            if command[0] == sys.executable and not re.search(r"Ran [1-9][0-9]* tests?", output):
                raise RuntimeError(f"{slot} collected no Python tests: {output}")
            display = ["python3", *command[1:]] if command[0] == sys.executable else command
            runs.append({"command": display, "output": output, "exit": process.returncode})
    return {"slot": slot, "directory": directory, "reviewed": commit, "runs": runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="e.g. P08 P09; default: all 16")
    parser.add_argument("--output", type=Path, help="write the run transcript as JSON")
    args = parser.parse_args()
    selected = json.loads((BATCH / "selection.json").read_text())
    commits = json.loads((BATCH / "versions.json").read_text())
    unknown = set(args.slots) - {record["slot"] for record in selected}
    if unknown:
        parser.error(f"unknown slots: {sorted(unknown)}")
    results = []
    for record in selected:
        slot = record["slot"]
        if args.slots and slot not in args.slots:
            continue
        results.append(verify(record, commits[slot]["final"]))
        print(slot, commits[slot]["final"][:10], "passed", flush=True)
    if args.output:
        transcript = {"batch": BATCH.name, "python": platform.python_version(), "node": subprocess.check_output(
            ["node", "--version"], text=True).strip(), "platform": platform.system(), "projects": results}
        args.output.write_text(json.dumps(transcript, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
