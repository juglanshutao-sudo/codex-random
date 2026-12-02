"""Launch a batch demo from a checkout. Web demos listen on localhost."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    tracking = json.loads((HERE / "tracking.json").read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot", choices=tracking.keys())
    parser.add_argument("--port", type=int, default=8765)
    options = parser.parse_args()
    if not 1 <= options.port <= 65535:
        parser.error("port must be in 1..65535")
    project = tracking[options.slot]
    command = project.get("launch")
    if not command:
        parser.exit(2, f"See {project['path']}/README.md for this project's current entry.\n")
    args = [str(options.port) if word == "{port}" else
            sys.executable if word == "python3" else word for word in command]
    os.chdir(ROOT / project["path"])
    if "{port}" in command:
        print(f"{project['title']} — http://127.0.0.1:{options.port}/", flush=True)
    os.execvp(args[0], args)


if __name__ == "__main__":
    main()
