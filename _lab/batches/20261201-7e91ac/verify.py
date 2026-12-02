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


def reproduce(project, scratch):
    """Replay saved experiments and compare their numerical products byte for byte."""
    slot = project.name[-3:]
    out = scratch / (slot + "-results")
    out.mkdir()
    data = project / "evidence"
    commands = {
        "p01": [["study.py", "audit", "--replay", "--out", "evidence"],
                ["coverage_bounds.py", "evidence/cells.csv", out / "finite-bounds.csv"]],
        "p02": [["experiment.py", out], ["pulse_phase.py", out / "pulse-phase.csv"]],
        "p03": [["seams.py", "verify", "evidence"], ["phase_sweep.py", out]],
        "p04": [["experiment.py", out], ["support_check.py", out / "thresholds.csv", out / "support.csv"]],
        "p15": [["tests/press_check.py"]],
        "p16": [["finger.py", "train", "--train", "data/train.tsv", "--output", out / "model.json"],
                ["finger.py", "evaluate", "--train", "data/train.tsv", "--test", "data/holdout.tsv",
                 "--output", out / "held-out.json"],
                ["finger.py", "evaluate", "--test", "data/alternate-demo.tsv", "--output", out / "alternate.json"]],
    }
    products = {
        "p01": ["finite-bounds.csv"],
        "p02": ["trials.csv", "cube.csv", "cycles.csv", "summary.json", "pulse-phase.csv"],
        "p03": ["phase-summary.csv", "phase-seeds.csv"],
        "p04": ["result.json", "profiles.csv", "thresholds.csv", "support.csv"],
        "p16": ["model.json", "held-out.json", "alternate.json"],
    }
    for args in commands.get(slot, []):
        print(f"{slot.upper()} reproduction: {' '.join(map(str, args))}", flush=True)
        subprocess.run([sys.executable, "-B", *args], cwd=project, check=True)
    for name in products.get(slot, []):
        saved = project / "data" / name if slot == "p16" and name == "model.json" else data / name
        if (out / name).read_bytes() != saved.read_bytes():
            raise RuntimeError(f"Reproduction differs from {saved}")
        print(f"{slot.upper()} byte match: {name}", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser", action="store_true", help="requires Chromium and Python Playwright")
    p.add_argument("--reproduce", action="store_true",
                   help="replay the four numerical studies, print proofs and piano model evaluation")
    args = p.parse_args()
    paths = sorted(ROOT.glob("*--7e91ac--p*/project.json"), key=lambda path: path.parent.name[-3:])
    slots = [json.loads(path.read_text())["slot"] for path in paths]
    if slots != [f"P{i:02}" for i in range(1, 17)]:
        raise SystemExit(f"Expected 16 unique accepted slots, found {slots}")
    with tempfile.TemporaryDirectory() as folder:
        for path in paths:
            run(path.parent, args.browser, Path(folder))
            if args.reproduce:
                reproduce(path.parent, Path(folder))
    subprocess.run([sys.executable, "-B", str(HERE / "report.py"), "--check"], check=True)
    print("16 project suites and batch report verified.")


if __name__ == "__main__":
    main()
