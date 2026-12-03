"""Run the independent probes in isolated child processes and save their logs."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

PROJECTS = {
    "p12": "paper-eclipse--d79ca99cb0--p12",
    "p13": "fork-normal--d79ca99cb0--p13",
    "p14": "interval-court--d79ca99cb0--p14",
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path, help="checkout root containing the project folders")
    parser.add_argument("--out", required=True, type=Path, help="directory for the generated files and logs")
    parser.add_argument("--project", nargs="+", choices=list(PROJECTS), default=list(PROJECTS))
    parser.add_argument("--stage", choices=("v1", "v3"), default="v3", help="expect initial or final behavior")
    args = parser.parse_args()
    bundle = Path(__file__).resolve().parent
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    failed = []
    for project in args.project:
        source = args.repo.resolve() / PROJECTS[project]
        if not source.is_dir():
            parser.error(f"missing project folder: {source}")
        directory = output / args.stage / project
        directory.mkdir(parents=True, exist_ok=True)
        command = [
            sys.executable, str(bundle / f"{project}.py"), str(source),
            str(directory), str(bundle / "fixtures" / project), args.stage,
        ]
        with (directory / "run.log").open("w", encoding="utf-8") as log:
            result = subprocess.run(
                command, cwd=directory, stdout=log, stderr=subprocess.STDOUT,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONOPTIMIZE": ""},
            )
        print(f"{project}: exit {result.returncode} | {directory / 'run.log'}", flush=True)
        if result.returncode:
            failed.append(project)
    return int(bool(failed))

if __name__ == "__main__":
    raise SystemExit(main())
