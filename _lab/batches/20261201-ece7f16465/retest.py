"""Run the 16 project regression suites on temporary copies of their deliverables."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def run(project, command):
    result = subprocess.run(command, cwd=project, text=True, capture_output=True,
                            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    output = result.stdout + result.stderr
    if result.returncode or re.search(r"^Ran 0 tests", output, re.MULTILINE):
        raise SystemExit(f"{project.name}: {' '.join(command)}\n{output}")
    return output


def main():
    projects = json.loads((BATCH / "receipt.json").read_text())["projects"]
    with TemporaryDirectory() as tmp:
        for slot, entry in sorted(projects.items()):
            project = Path(tmp) / entry["path"]
            shutil.copytree(ROOT / entry["path"], project, ignore=shutil.ignore_patterns("__pycache__"))
            if slot == "P09":
                result = run(project, ["node", "tests/rules.cjs"]).strip()
            elif slot == "P13":
                output = run(project, ["node", "--test-reporter=tap", "tests/engine.test.mjs"])
                result = re.search(r"^# (pass [1-9][0-9]*)$", output, re.MULTILINE).group(1)
            else:
                start = "tests" if (project / "tests").is_dir() else "."
                output = run(project, [sys.executable, "-B", "-m", "unittest", "discover", "-s", start])
                result = re.search(r"Ran ([1-9][0-9]* tests?)", output).group(1)
            print(f"{slot} {project.name} — {result}", flush=True)


if __name__ == "__main__":
    main()
