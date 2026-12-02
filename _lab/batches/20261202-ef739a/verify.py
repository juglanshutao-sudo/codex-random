"""Run the batch's release checks in disposable project copies.

python verify.py                    # CLI test suites and game/graphics core
python verify.py --browser          # additionally operate both UIs in Chromium
python verify.py --slot P03         # run one project
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PYTHON = sys.executable


def find_projects():
    result = {}
    for path in ROOT.glob("*--ef739a--p*/project.json"):
        data = json.loads(path.read_text())
        slot = data["slot"]
        if slot in result or data["batch_id"] != HERE.name or data["project_id"] != f"{HERE.name}-{slot}":
            raise ValueError(f"conflicting project identity at {path}")
        result[slot] = path.parent
    if sorted(result) != [f"P{i:02}" for i in range(1,17)]:
        raise ValueError("the checkout must contain all sixteen project directories")
    return result


def run(slot, original, temp, browser):
    dest = temp / original.name
    shutil.copytree(original, dest, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    if slot == "P10":
        commands = [["node", "tests/engine.cjs"]]
        if browser:
            commands.append([PYTHON, "-B", "tests/browser.py"])
    elif slot == "P11":
        commands = [["node", "evidence/sampling.cjs"]]
        if browser:
            commands.append([PYTHON, "-B", "evidence/check_workflow.py"])
    else:
        if not list(dest.glob("test*.py")):
            raise ValueError(f"{slot}: missing test suite")
        commands = [[PYTHON, "-B", "-m", "unittest", "discover", "-v"]]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    for cmd in commands:
        print(f"{slot} {dest.name} $ {' '.join(cmd)}", flush=True)
        subprocess.run(cmd, check=True, cwd=dest, env=env)
    if slot not in {"P10", "P11"}:
        example = shlex.split(json.loads((dest / "project.json").read_text())["run"])
        if example[0] != "python3" or not (dest / example[1]).is_file():
            raise ValueError(f"{slot}: unavailable Python example entry point")
        print(f"{slot} sample $ {shlex.join(example)}", flush=True)
        output = subprocess.run([PYTHON, "-B", *example[1:]], check=True, cwd=dest,
                                env=env, stdout=subprocess.PIPE).stdout
        print(f"{slot} sample output {len(output)} bytes  sha256={hashlib.sha256(output).hexdigest()}", flush=True)
    # Bind the verified programs to file contents independently of mutable branches.
    h = hashlib.sha256()
    paths = [p for p in original.rglob("*") if p.is_file() and p.suffix in {".py",".js",".cjs",".css",".html"}
             and "__pycache__" not in p.parts]
    for path in sorted(paths):
        h.update(path.relative_to(original).as_posix().encode() + b"\0")
        h.update(hashlib.sha256(path.read_bytes()).digest())
    print(f"{slot} PASS  source_sha256={h.hexdigest()}  files={len(paths)}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", action="store_true")
    parser.add_argument("--slot", action="append")
    args = parser.parse_args()
    projects = find_projects()
    slots = args.slot or sorted(projects)
    with tempfile.TemporaryDirectory(prefix="ef739a-check-") as tmp:
        for slot in slots:
            run(slot, projects[slot], Path(tmp), args.browser)
