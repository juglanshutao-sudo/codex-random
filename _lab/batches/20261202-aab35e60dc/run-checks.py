"""Run only the selected batch's commands in their declared project directories."""
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

def main():
    print(platform.platform(), sys.version, flush=True)
    for binary in ("node", "chromium", "google-chrome", "ffmpeg"):
        print(binary, shutil.which(binary), flush=True)
    failures = []
    for task in json.loads((HERE / "checks.json").read_text())["tasks"]:
        folder = (ROOT / task["directory"]).resolve()
        if folder.parent != ROOT or "--aab35e--p" not in folder.name:
            raise ValueError(f"Invalid project directory {folder}")
        for command in task["commands"]:
            print(f"$ {folder.name} {command}", flush=True)
            result = subprocess.run(command, cwd=folder, check=False)
            if result.returncode:
                failures.append([folder.name, command, result.returncode])
    if failures:
        raise SystemExit(f"Failed commands: {failures}")

if __name__ == "__main__":
    main()
