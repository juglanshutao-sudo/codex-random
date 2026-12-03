"""Run one delivered project's documented checks in an isolated temporary copy."""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    tracking = json.loads((HERE / "tracking.json").read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot", choices=list(tracking))
    args = parser.parse_args()
    entry = tracking[args.slot]
    commands = entry.get("checks")
    if not commands:
        parser.exit(2, "No batch-level verification command recorded for this slot yet. See its README.\n")
    with tempfile.TemporaryDirectory(prefix=args.slot.lower() + "-check-") as folder:
        work = Path(folder) / entry["path"]
        shutil.copytree(ROOT / entry["path"], work, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        for n, command in enumerate(commands):
            args = [str(Path(folder) / f"output-{n}") if word == "{output}" else word for word in command]
            print("$", shlex.join(args), flush=True)
            subprocess.run(args, cwd=work, check=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


if __name__ == "__main__":
    main()
