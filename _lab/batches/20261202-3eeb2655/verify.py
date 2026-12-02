"""Run the batch's reproducible checks from tracked files in a disposable directory."""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[3]
UNIT = "python -B -m unittest -q"
CHECKS = {
    1: [UNIT, "python -B experiment.py --verify", "python -B reviews/oracles/adaptive_oracle.py"],
    2: [UNIT, "python -B experiment.py --out verify-run", "python -B allocation.py --primary verify-run/trials.csv.gz --out verify-allocation"],
    3: [UNIT, "python -B reviews/replication/check_clock.py . verify-run", "python -B reviews/review_p03.py ."],
    4: [UNIT, "python -B reviews/review_p04.py", "python -B shelf.py fit examples/week.csv --demand-ceiling 12"],
    5: [UNIT, "python -B evidence/check_layout.py", "python -B scene_eighths.py examples/tide.fountain --out verify-work-order"],
    6: [UNIT, "python -B evidence/check_c.py", "python -B plural_witness.py examples/django-pl.po --at 22 --at 111"],
    7: [UNIT], 8: [UNIT, "python -B evidence/readback.py"],
    9: ["node tests/engine.test.js"],
    10: ["python -B -m unittest discover -s tests -q"],
    11: ["python -B check.py verify-take", "python -B check_atlas.py"],
    12: [UNIT, "python -B verify_graph.py", "python -B verify_dst.py"],
    13: [UNIT, "python -B choir.py replay examples/festival.jsonl --base examples/festival.csv --verify"],
    14: ["node tests/graph.js", "node tests/atlas.js"],
    15: [UNIT, "python -B ledger.py decode examples/frame-model.json examples/repeat.wav", "python -B evaluate.py",
         "python -B reviews/independent_audit.py", "python -B probe_scores.py"],
    16: [UNIT, "python -B braid.py verify examples/pure-commutator.json", "python -B braid.py verify examples/compact.json",
         "python -B reviews/independent_audit.py ."],
}
BROWSER = {9: "python tests/browser.py --stage audit", 10: "python tests/browser.py --stage audit",
           12: "python evidence/browser_check.py audit", 14: "python tests/browser.py"}


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def run(slot, ref, temp, browser):
    suffix = f"--3eeb--p{slot:02}"
    projects = git("ls-tree", "--name-only", ref + ":projects").splitlines()
    paths = [f"projects/{slug}" for slug in projects if slug.endswith(suffix)]
    if len(paths) != 1:
        raise ValueError(f"P{slot:02} directory is missing or ambiguous")
    path, = paths
    archive = temp / "project.tar"
    git("archive", "--format=tar", "--output=" + str(archive), ref, "--", path)
    with tarfile.open(archive) as tar:
        tar.extractall(temp, filter="data")
    archive.unlink()
    directory = temp / path
    meta = json.loads((directory / "project.json").read_text())
    for item in [meta["demo"], *meta["review_files"], "README.md"]:
        if not (directory / item).exists():
            raise FileNotFoundError(path + "/" + item)
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(directory) + os.pathsep + env.get("PYTHONPATH", "")
    commands = CHECKS[slot] + ([BROWSER[slot]] if browser and slot in BROWSER else [])
    results = []
    for command in commands:
        argv = shlex.split(command)
        if argv[0] == "python":
            argv[0] = sys.executable
        proc = subprocess.run(argv, cwd=directory, env=env, capture_output=True, text=True)
        if proc.returncode:
            raise RuntimeError(f"{path}: {command}\n{proc.stderr}\n{proc.stdout}")
        lines = (proc.stderr + proc.stdout).strip().splitlines()
        if slot == 15 and command.endswith(" evaluate.py"):
            observed = json.loads(proc.stdout)
            reference = json.loads((directory / "evidence/held-out.json").read_text())
            if observed != reference:
                raise ValueError("Frozen CTC evaluation differs from tracked evidence")
            lines = [f"{label}: {group['exact']}/{group['phrases']} exact"
                     for label, group in observed['groups'].items()]
        if slot == 15 and command in {"python -B reviews/independent_audit.py", "python -B probe_scores.py"}:
            filename = ("reviews/independent_results.json" if "reviews/" in command
                        else "evidence/v3-scores.json")
            if json.loads(proc.stdout) != json.loads((directory / filename).read_text()):
                raise ValueError(f"Reproduced scores differ from {filename}")
            lines = [f"Reproduced {filename}"]
        results.append(dict(command=command, exit_code=proc.returncode, output_tail=lines[-5:]))
    return dict(slot=meta["slot"], directory=path, tree=git("rev-parse", ref + ":" + path), checks=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--slot", type=int, choices=CHECKS.keys(), action="append")
    parser.add_argument("--browser", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    ref = git("rev-parse", "--verify", args.ref + "^{commit}")
    results = []
    for slot in args.slot or CHECKS:
        with tempfile.TemporaryDirectory() as tmp:
            results.append(run(slot, ref, Path(tmp), args.browser))
        print(f"P{slot:02} completed", flush=True)
    if args.report:
        args.report.write_text(json.dumps(dict(source_commit=ref, python=sys.version.split()[0],
            browser=args.browser, projects=results), ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
