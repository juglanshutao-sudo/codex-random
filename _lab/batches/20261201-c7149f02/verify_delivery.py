"""Verify this batch's catalog entries, review records and optional project suites."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
BATCH = "20261201-c7149f02"
RESEARCH = {"P01", "P02", "P03", "P04"}
DEMAND = {
    "P05": "docs/sources.md",
    "P06": "docs/references.md",
    "P07": "docs/sources.md",
    "P08": "docs/references.md",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_catalog():
    catalog = {row["path"]: row for row in load(ROOT / "_lab/catalog/projects.json")}
    projects = {}
    for path in sorted(ROOT.glob("*--c714--p*/project.json")):
        data = load(path)
        directory = path.parent
        slot = directory.name.split("--")[-1].upper()
        assert slot not in projects and data["project_id"] == BATCH + "-" + slot, path
        projects[slot] = directory
        row = catalog[directory.name]
        assert row["source_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest(), path
        for key in ("project_id", "category", "status", "review", "demo", "batch_id"):
            assert row[key] == data[key], (slot, key)
        assert row["summary"] and row["status"] == "研发及独立复验通过", slot
        revision = data["reviewed_source_commit"]
        assert re.fullmatch(r"[a-f0-9]{40}", revision), (slot, revision)
        reviewers = set(data["reviewers"])
        assert len(reviewers) >= (3 if slot in RESEARCH else 1), (slot, reviewers)
        assert "/root/" + slot.lower() not in reviewers, (slot, reviewers)
        demos = data["demo"] if isinstance(data["demo"], list) else [data["demo"]]
        review_index = Path(data["review"])
        files = ["README.md", review_index, *demos, *data.get("demo_files", [])]
        for reviewer in reviewers:
            review = review_index.parent / (reviewer.rsplit("/", 1)[-1] + ".md")
            assert revision[:7] in (directory / review).read_text(), (slot, review, revision)
            files.append(review)
        if slot in DEMAND:
            files.append(DEMAND[slot])
        for relative in files:
            target = (directory / relative).resolve()
            assert directory in target.parents and target.is_file(), (slot, relative)
        print(f"{slot}  {revision[:12]}  {len(reviewers)} reviewer(s)  {directory.name}")
    assert set(projects) == {f"P{i:02}" for i in range(1, 17)}, projects
    print("Verified metadata hashes, review version references and artifact paths for all 16 slots.")
    return projects


def commands(slot, project):
    if slot == "P09":
        return [
            ["node", "tests/engine.test.js"],
            ["node", "tests/balance.js"],
            [sys.executable, "-B", "tests/browser.py"],
            [sys.executable, "-B", "tests/forks.py"],
        ]
    if slot == "P15":
        return [
            ["node", "tests/rules.js"],
            [sys.executable, "-B", "tests/checker.py"],
            [sys.executable, "-B", "verify.py", "demo/saltmere.json"],
            [sys.executable, "-B", "tests/browser.py"],
        ]
    command = [sys.executable, "-B", "-m", "unittest", "discover"]
    if (project / "tests").is_dir():
        command.extend(["-s", "tests"])
    return [command]


def run_suites(projects):
    results = []
    for slot, project in sorted(projects.items()):
        with tempfile.TemporaryDirectory(prefix="c714-test-") as work:
            copy = Path(work) / project.name
            shutil.copytree(project, copy, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
            for command in commands(slot, copy):
                run = subprocess.run(command, cwd=copy, capture_output=True, text=True, timeout=300,
                                     env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "MPLBACKEND": "Agg"})
                output = run.stdout + run.stderr
                if run.returncode or "Ran 0 tests" in output:
                    raise RuntimeError(f"{slot} {command}\n{output[-4000:]}")
                headline = next((line for line in output.splitlines()
                                 if re.search(r"Ran \d+ tests?|ℹ tests \d|# tests \d", line)), None)
                if not headline:
                    try:
                        headline = json.dumps(json.loads(run.stdout), ensure_ascii=False)
                    except ValueError:
                        headline = next(iter(reversed(run.stdout.strip().splitlines())), "exit 0")
                portable = ["python" if arg == sys.executable else arg for arg in command]
                results.append(dict(slot=slot, command=portable, exit=run.returncode, result=headline))
                print(slot, " ".join(portable), headline, flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-tests", action="store_true", help="Run project suites in disposable copies")
    parser.add_argument("--save-results", type=Path, help="Write machine-readable suite results")
    args = parser.parse_args()
    if args.save_results and not args.run_tests:
        parser.error("--save-results requires --run-tests")
    found = verify_catalog()
    if args.run_tests:
        results = run_suites(found)
        if args.save_results:
            args.save_results.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
