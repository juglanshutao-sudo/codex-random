"""Run project verification from standalone copies and report exact tested inputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def verify(project):
    with tempfile.TemporaryDirectory(prefix=project.name + "-") as temporary:
        workspace = Path(temporary)
        copy = workspace / "project"
        shutil.copytree(project, copy, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        digest = hashlib.sha256()
        for file in sorted(copy.rglob("*")):
            if file.is_file():
                digest.update(file.relative_to(copy).as_posix().encode() + b"\0")
                digest.update(hashlib.sha256(file.read_bytes()).digest())
        command = ["bash", str(copy / "verify.sh")]
        result = subprocess.run(command, cwd=workspace, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                                capture_output=True, text=True, errors="replace")
        return dict(project=project.name, snapshot_sha256=digest.hexdigest(), returncode=result.returncode,
                    output=(result.stdout + result.stderr).replace(str(workspace), "<temp>")[-3200:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="P01 to P16; default runs all projects")
    parser.add_argument("--jobs", type=int, choices=range(1, 7), default=2)
    parser.add_argument("--output", type=Path, help="optional JSON receipt outside project directories")
    args = parser.parse_args()
    projects = sorted(ROOT.glob("*--8e47ad13--p??"), key=lambda p: p.name[-3:])
    slots = {slot.lower() for slot in args.slots} or {f"p{i:02}" for i in range(1, 17)}
    selected = [p for p in projects if p.name[-3:] in slots]
    if {p.name[-3:] for p in selected} != slots:
        parser.error("one or more requested projects are absent")
    with ThreadPoolExecutor(max_workers=args.jobs) as executor:
        results = list(executor.map(verify, selected))
    for result in results:
        print(result["project"], result["returncode"], result["snapshot_sha256"])
        if result["returncode"]:
            print(result["output"])
    if args.output:
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    return int(any(result["returncode"] for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
