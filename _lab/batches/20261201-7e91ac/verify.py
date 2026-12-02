"""Run all sixteen suites from the checkout, optionally exercise both real UIs."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def run(project, browser, scratch):
    slot = project.name.rsplit("--", 1)[1]
    python = [sys.executable, "-B"]
    if slot in {"p09", "p13"}:
        commands = [["node", "engine.test.mjs"]]
        if browser:
            script = "browser_check.py" if slot == "p09" else "browser.py"
            commands.append(python + ["tools/" + script])
            # The browser probes save fresh screenshots next to the originals.
            # Run them in a private copy so validation never rewrites the release.
            dest = scratch / project.name
            shutil.copytree(project, dest)
            project = dest
    else:
        commands = [python + ["-m", "unittest", "discover", "-s",
                              "tests" if (project/"tests").is_dir() else ".", "-v"]]
    for command in commands:
        print(f"\n{slot.upper()} {project.name}  {' '.join(command)}", flush=True)
        subprocess.run(command, cwd=project, check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser", action="store_true", help="requires Chromium and Python Playwright")
    browser = p.parse_args().browser
    paths = sorted(ROOT.glob("*--7e91ac--p*/project.json"), key=lambda path: path.parent.name[-3:])
    slots = [json.loads(path.read_text())["slot"] for path in paths]
    if slots != [f"P{i:02}" for i in range(1, 17)]:
        raise SystemExit(f"Expected 16 unique accepted slots, found {slots}")
    with tempfile.TemporaryDirectory() as folder:
        for path in paths:
            run(path.parent, browser, Path(folder))
    subprocess.run([sys.executable, "-B", str(HERE / "report.py"), "--check"], check=True)
    print("16 project suites and batch report verified.")


if __name__ == "__main__":
    main()
